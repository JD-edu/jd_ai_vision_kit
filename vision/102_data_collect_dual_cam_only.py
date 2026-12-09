import os
import cv2
import uuid
from datetime import datetime
from schema import (
    PhysicalAISample, CameraInfo, ObjectInfo, Observation, 
    EpisodeStep, Action, Outcome, save_sample, utc_now_iso
)

def collect_vision_data_live():
    # 1. 초기 설정
    base_path = "dataset/vision_inspection"
    image_dir = os.path.join(base_path, "images")
    json_dir = os.path.join(base_path, "annotations")
    for d in [image_dir, json_dir]: os.makedirs(d, exist_ok=True)

    cap0 = cv2.VideoCapture(0)
    cap1 = cv2.VideoCapture(1)
    
    # 해상도 고정
    for cap in [cap0, cap1]:
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

    if not cap0.isOpened() or not cap1.isOpened():
        print("❌ 카메라 연결을 확인하세요.")
        return

    # 세션 정보 입력 (최초 1회)
    instance_name = input("시료 기본 이름을 입력하세요: ").strip()
    img_index = 1

    print("\n" + "="*50)
    print(f"  시료명: {instance_name} | 데이터 습득 시작")
    print("  [s] 키: 양품(Normal) 저장")
    print("  [d] 키: 불량(Defect) 저장")
    print("  [q] 키: 종료")
    print("="*50)

    while True:
        ret0, frame0 = cap0.read()
        ret1, frame1 = cap1.read()

        if not ret0 or not ret1:
            continue

        # 화면 표시용 텍스트 추가
        display_frame0 = frame0.copy()
        display_frame1 = frame1.copy()
        cv2.putText(display_frame0, f"TOP - Index: {img_index}", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
        cv2.putText(display_frame1, f"SIDE - [s]:Normal [d]:Defect", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)

        cv2.imshow('Camera TOP (0)', display_frame0)
        cv2.imshow('Camera SIDE (1)', display_frame1)

        key = cv2.waitKey(1) & 0xFF

        # 저장 로직 (s: 양품, d: 불량)
        if key == ord('s') or key == ord('d'):
            is_defective = (key == ord('d'))
            label_str = "defect" if is_defective else "normal"
            
            # 1. ID 및 경로 생성
            sample_id = f"{instance_name}_{img_index:04d}_{label_str}"
            path_top = os.path.join(image_dir, f"{sample_id}_top.jpg")
            path_side = os.path.join(image_dir, f"{sample_id}_side.jpg")

            # 2. 이미지 물리 저장 (텍스트 없는 원본 저장)
            cv2.imwrite(path_top, frame0)
            cv2.imwrite(path_side, frame1)

            # 3. Schema에 따른 데이터 생성
            obj = ObjectInfo(
                object_id=f"obj_{img_index:04d}",
                category="inspection_target",
                instance_name=instance_name,
                is_defective=is_defective,
                defect_type="torn_edge" if is_defective else None
            )

            sample = PhysicalAISample(
                schema_version="1.0.0",
                sample_id=sample_id,
                episode_id=f"ep_{datetime.now().strftime('%Y%m%d')}",
                task_type="vision_inspection",
                split="unassigned",
                created_at=utc_now_iso(),
                dataset_name="vision_kit_v1",
                dataset_source="manual_inspection",
                cameras=[
                    CameraInfo(camera_id="cam_0", name="top", mount_position="top", resolution=[640, 480]),
                    CameraInfo(camera_id="cam_1", name="side", mount_position="side", resolution=[640, 480])
                ],
                objects=[obj],
                step=EpisodeStep(
                    step_index=0,
                    observation=Observation(timestamp=utc_now_iso(), image_paths=[path_top, path_side]),
                    action=Action(timestamp=utc_now_iso(), action_type="none"),
                    outcome=Outcome(timestamp=utc_now_iso(), result="failure" if is_defective else "success")
                )
            )

            # 4. JSON 저장
            save_sample(sample, os.path.join(json_dir, f"{sample_id}.json"))
            print(f"✅ Saved {img_index:04d} as [{label_str.upper()}]")
            
            img_index += 1

        elif key == ord('q'):
            print("세션을 종료합니다.")
            break

    cap0.release()
    cap1.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    collect_vision_data_live()