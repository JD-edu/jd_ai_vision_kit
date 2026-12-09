import cv2
import os
import glob
import numpy as np

def preprocess_with_roi(input_dir, output_dir, target_size=(224, 224)):
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    image_files = glob.glob(os.path.join(input_dir, "*.jpg")) # Top 카메라 이미지만 필터링

    for img_path in image_files:
        img = cv2.imread(img_path)
        if img is None: continue

        height, width = img.shape[:2]

        # --- ROI 설정 (프레임 제거) ---
        # 이미지의 왼쪽 약 25%, 상단 약 20%를 잘라낸다고 가정 (이미지에 맞춰 조정하세요)
        # 픽셀 좌표 기준: img[y_start:y_end, x_start:x_end]
        roi_x_start = int(width * 0.25)
        roi_y_start = int(height * 0.15)
        
        roi_img = img[roi_y_start:height, roi_x_start:width]
        # ----------------------------

        # 이후 로직은 잘려진 roi_img 내에서 물체 검출
        gray = cv2.cvtColor(roi_img, cv2.COLOR_BGR2GRAY)
        blurred = cv2.GaussianBlur(gray, (7, 7), 0)
        
        # 배경색과 물체색의 대비를 이용 (Otsu 이진화)
        _, thresh = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)

        contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        if contours:
            # 면적이 너무 작은 노이즈는 무시하고 가장 큰 것 선택
            c = max(contours, key=cv2.contourArea)
            if cv2.contourArea(c) < 500: # 너무 작으면 무시
                continue

            x, y, w, h = cv2.boundingRect(c)
            center_x, center_y = x + w // 2, y + h // 2

            # 물체 주변을 정사각형으로 Crop
            padding = 60
            crop_size = max(w, h) + padding
            
            x1 = max(0, center_x - crop_size // 2)
            y1 = max(0, center_y - crop_size // 2)
            x2 = min(roi_img.shape[1], x1 + crop_size)
            y2 = min(roi_img.shape[0], y1 + crop_size)

            final_crop = roi_img[y1:y2, x1:x2]
            
            if final_crop.size != 0:
                final_res = cv2.resize(final_crop, target_size)
                file_name = os.path.basename(img_path)
                cv2.imwrite(os.path.join(output_dir, file_name), final_res)
    print("✅ 모든 이미지 전처리 완료!")

if __name__ == "__main__":
    # 경로 설정 (본인의 환경에 맞게 수정하세요)
    INPUT_PATH = "dataset/vision_inspection/images"
    OUTPUT_PATH = "dataset/vision_inspection/processed_images"
    
    preprocess_with_roi(INPUT_PATH, OUTPUT_PATH)