import cv2
import torch
import torch.nn as nn
from torchvision import models, transforms
from PIL import Image
import numpy as np
import time

# ==========================================
# 1. 모델 및 전처리 설정
# ==========================================
def load_trained_model(model_path, device):
    model = models.resnet18()
    model.fc = nn.Linear(model.fc.in_features, 2)
    model.load_state_dict(torch.load(model_path, map_location=device))
    model = model.to(device)
    model.eval()
    return model

inference_transform = transforms.Compose([
    transforms.Resize((224, 448)), # 224x224 두 장 합본
    transforms.ToTensor(),
    transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
])

# ==========================================
# 2. 실시간 Object Localization & Cropping
# ==========================================
def get_cropped_object(frame, target_size=224):
    """
    영상 내에서 물체를 찾아 중앙을 기준으로 Crop합니다. (전처리 스크립트 로직과 일치)
    """
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    blurred = cv2.GaussianBlur(gray, (7, 7), 0)
    _, thresh = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    
    if contours:
        c = max(contours, key=cv2.contourArea)
        if cv2.contourArea(c) < 3000:  # 너무 작으면 물체가 없는 것으로 간주
            return None, None
            
        x, y, w, h = cv2.boundingRect(c)
        center_x, center_y = x + w // 2, y + h // 2
        
        # 정사각형 Crop 영역 계산 (전처리 시 padding 60 적용했던 것 유지)
        crop_size = max(w, h) + 60
        x1 = max(0, center_x - crop_size // 2)
        y1 = max(0, center_y - crop_size // 2)
        x2 = min(frame.shape[1], x1 + crop_size)
        y2 = min(frame.shape[0], y1 + crop_size)
        
        cropped = frame[y1:y2, x1:x2]
        # 모델 입력 규격에 맞게 리사이즈
        resized = cv2.resize(cropped, (target_size, target_size))
        return resized, (x, y, w, h) # 잘린 이미지와 위치 정보 반환
    
    return None, None

# ==========================================
# 3. Main Inference Loop
# ==========================================
def run_live_inference():
    MODEL_PATH = "vision_inspection_model.pth"
    CLASS_NAMES = ["Normal", "Defect"]
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = load_trained_model(MODEL_PATH, device)

    cap_top = cv2.VideoCapture(0)
    cap_side = cv2.VideoCapture(1)

    while True:
        ret_t, frame_t = cap_top.read()
        ret_s, frame_s = cap_side.read()
        if not ret_t or not ret_s: break

        # 1. 각 카메라에서 물체 영역만 Crop 수행
        # 전처리 때 프레임 잘랐던 것(ROI)이 필요하면 여기서 좌표 슬라이싱 먼저 수행
        crop_t, rect_t = get_cropped_object(frame_t)
        crop_s, rect_s = get_cropped_object(frame_s)

        # 2. 양쪽 카메라 모두에서 물체가 감지되었을 때만 추론
        if crop_t is not None and crop_s is not None:
            # OpenCV -> PIL 및 합치기
            pil_t = Image.fromarray(cv2.cvtColor(crop_t, cv2.COLOR_BGR2RGB))
            pil_s = Image.fromarray(cv2.cvtColor(crop_s, cv2.COLOR_BGR2RGB))
            
            combined_pil = Image.new('RGB', (448, 224))
            combined_pil.paste(pil_t, (0, 0))
            combined_pil.paste(pil_s, (224, 0))

            # 추론
            input_tensor = inference_transform(combined_pil).unsqueeze(0).to(device)
            with torch.no_grad():
                outputs = model(input_tensor)
                probs = nn.functional.softmax(outputs[0], dim=0)
                conf, pred = torch.max(probs, 0)

            res_text = CLASS_NAMES[pred.item()]
            res_conf = conf.item() * 100
            color = (0, 255, 0) if pred == 0 else (0, 0, 255)

            # --- 시각화 ---
            # 원본 영상에 물체 위치 사각형 표시
            tx, ty, tw, th = rect_t
            cv2.rectangle(frame_t, (tx, ty), (tx+tw, ty+th), color, 2)
            cv2.putText(frame_t, f"{res_text} {res_conf:.1f}%", (tx, ty-10), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
        else:
            res_text = "Searching..."
            color = (255, 255, 255)

        # 결과 화면 구성 (Top/Side 원본 합치기)
        display = cv2.hconcat([frame_t, frame_s])
        cv2.putText(display, f"Status: {res_text}", (20, 40), 
                    cv2.FONT_HERSHEY_SIMPLEX, 1, color, 2)
        
        cv2.imshow("Object-Centric Inference", display)
        if cv2.waitKey(1) & 0xFF == ord('q'): break

    cap_top.release(); cap_side.release(); cv2.destroyAllWindows()

if __name__ == "__main__":
    run_live_inference()