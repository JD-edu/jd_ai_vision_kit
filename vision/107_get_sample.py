import cv2
import os
import time

def save_test_images():
    # 1. 저장 디렉토리 설정
    base_dir = "test_samples"
    raw_dir = os.path.join(base_dir, "raw")        # 전체 화면
    crop_dir = os.path.join(base_dir, "cropped")  # 물체 중심 (추론 테스트용)
    
    for d in [raw_dir, crop_dir]:
        os.makedirs(d, exist_ok=True)

    # 2. 카메라 설정
    cap_top = cv2.VideoCapture(0)
    cap_side = cv2.VideoCapture(1)
    
    for cap in [cap_top, cap_side]:
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

    print("\n" + "="*40)
    print(" 📸 추론 테스트 데이터 수집 모드")
    print(" [s] 키: 현재 화면 저장 (Raw & Crop)")
    print(" [q] 키: 종료")
    print("="*40)

    count = 1

    while True:
        ret_t, frame_t = cap_top.read()
        ret_s, frame_s = cap_side.read()
        if not ret_t or not ret_s: continue

        # 화면 표시 (사용자 확인용)
        display = cv2.hconcat([frame_t, frame_s])
        cv2.putText(display, f"Ready to capture: {count:03d}", (20, 40), 
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
        
        cv2.imshow("Capture Test Images", display)
        
        key = cv2.waitKey(1) & 0xFF
        
        if key == ord('s'):
            # 파일명 생성 (타임스탬프 포함)
            ts = time.strftime("%Y%m%d_%H%M%S")
            
            # 1. 원본 저장
            cv2.imwrite(os.path.join(raw_dir, f"test_{count:03d}_{ts}_top.jpg"), frame_t)
            cv2.imwrite(os.path.join(raw_dir, f"test_{count:03d}_{ts}_side.jpg"), frame_s)
            
            # 2. 물체 중심 Crop 저장 (추론 코드 로직과 동일하게 수행)
            # 여기서는 편의상 전체 이미지도 저장하지만, 아까 만든 Crop 로직을 통과시켜도 됩니다.
            # 지금은 나중에 추론 코드에서 이 파일을 읽어 직접 Crop을 테스트하기 위해 원본 위주로 저장합니다.
            
            print(f"✅ {count:03d}번 샘플 저장 완료 (raw 폴더)")
            count += 1
            
        elif key == ord('q'):
            break

    cap_top.release()
    cap_side.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    save_test_images()