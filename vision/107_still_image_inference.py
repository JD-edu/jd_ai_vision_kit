import cv2
import torch
import torch.nn as nn
from torchvision import models, transforms
from PIL import Image
import numpy as np
import os

# ==========================================
# 1. 모델 로드 및 전처리 설정
# ==========================================
def load_model(model_path, device):
    model = models.resnet18()
    model.fc = nn.Linear(model.fc.in_features, 2)
    model.load_state_dict(torch.load(model_path, map_location=device))
    model = model.to(device)
    model.eval()
    return model

# 학습 시와 동일한 Transform 적용
inference_transform = transforms.Compose([
    transforms.Resize((224, 448)),
    transforms.ToTensor(),
    transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
])

# ==========================================
# 2. 물체 감지 및 Crop 함수 (이전 단계와 동일)
# ==========================================
def get_cropped_object(frame, target_size=224):
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    blurred = cv2.GaussianBlur(gray, (7, 7), 0)
    _, thresh = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    
    if contours:
        c = max(contours, key=cv2.contourArea)
        if cv2.contourArea(c) < 2000: return None
            
        x, y, w, h = cv2.boundingRect(c)
        center_x, center_y = x + w // 2, y + h // 2
        
        crop_size = max(w, h) + 60
        x1 = max(0, center_x - crop_size // 2)
        y1 = max(0, center_y - crop_size // 2)
        x2 = min(frame.shape[1], x1 + crop_size)
        y2 = min(frame.shape[0], y1 + crop_size)
        
        cropped = frame[y1:y2, x1:x2]
        return cv2.resize(cropped, (target_size, target_size))
    return None

# ==========================================
# 3. 메인 추론 함수
# ==========================================
def predict_from_files(top_img_path, side_img_path, model_path="vision_inspection_model.pth"):
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = load_model(model_path, device)
    class_names = ["Normal", "Defect"]

    # 1. 이미지 읽기
    frame_t = cv2.imread(top_img_path)
    frame_s = cv2.imread(side_img_path)

    if frame_t is None or frame_s is None:
        print("❌ 이미지 파일을 찾을 수 없습니다.")
        return

    # 2. 각각 Crop 수행 (학습 데이터셋 형식 맞추기)
    crop_t = get_cropped_object(frame_t)
    crop_s = get_cropped_object(frame_s)

    if crop_t is not None and crop_s is not None:
        # PIL 변환 및 합치기 (Early Fusion)
        pil_t = Image.fromarray(cv2.cvtColor(crop_t, cv2.COLOR_BGR2RGB))
        pil_s = Image.fromarray(cv2.cvtColor(crop_s, cv2.COLOR_BGR2RGB))
        
        combined_pil = Image.new('RGB', (448, 224))
        combined_pil.paste(pil_t, (0, 0))
        combined_pil.paste(pil_s, (224, 0))

        # 3. 모델 입력 및 추론
        input_tensor = inference_transform(combined_pil).unsqueeze(0).to(device)
        with torch.no_grad():
            outputs = model(input_tensor)
            probs = nn.functional.softmax(outputs[0], dim=0)
            conf, pred = torch.max(probs, 0)

        # 4. 결과 출력
        res_text = class_names[pred.item()]
        res_conf = conf.item() * 100
        color = (0, 255, 0) if pred == 0 else (0, 0, 255)

        print(f"📌 판정 결과: {res_text} ({res_conf:.2f}%)")

        # 시각화 (원본 이미지 합치기)
        display = cv2.hconcat([frame_t, frame_s])
        cv2.putText(display, f"RESULT: {res_text} ({res_conf:.1f}%)", (30, 60), 
                    cv2.FONT_HERSHEY_SIMPLEX, 1.5, color, 3)
        
        cv2.imshow("Inference Result", display)
        cv2.waitKey(0) # 아무 키나 누르면 닫힘
        cv2.destroyAllWindows()
    else:
        print("❌ 물체를 감지하지 못했습니다.")

# --- 실행 예시 ---
if __name__ == "__main__":
    # 방금 저장한 이미지 경로를 넣어주세요
    TOP_IMG = "test_samples/raw/test_001_20260421_121030_top.jpg"
    SIDE_IMG = "test_samples/raw/test_001_20260421_121030_top.jpg"
    
    predict_from_files(TOP_IMG, SIDE_IMG)