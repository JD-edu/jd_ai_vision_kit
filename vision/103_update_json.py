
import json
import os
import glob

def upgrade_json_version(old_json_dir, new_json_dir, new_img_dir):
    # 1. 새 폴더 생성
    if not os.path.exists(new_json_dir):
        os.makedirs(new_json_dir)

    json_files = glob.glob(os.path.join(old_json_dir, "*.json"))
    print(f"총 {len(json_files)}개의 데이터를 'v2'로 업그레이드합니다...")

    for json_path in json_files:
        with open(json_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        # 2. 이미지 경로만 새 경로(processed_images)로 변경
        old_paths = data['step']['observation']['image_paths']
        new_paths = [os.path.join(new_img_dir, os.path.basename(p)) for p in old_paths]
        data['step']['observation']['image_paths'] = new_paths

        # 3. 데이터 버전 및 전처리 기록 추가 (나중에 관리하기 편함)
        data['schema_version'] = "1.1.0"  # 버전업
        data['custom']['preprocessing'] = "roi_cropped_224x224"

        # 4. 새 폴더에 같은 이름으로 저장
        file_name = os.path.basename(json_path)
        with open(os.path.join(new_json_dir, file_name), 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=4, ensure_ascii=False)

    print(f"✅ 업그레이드 완료! 새 경로는 '{new_json_dir}' 입니다.")

# 실행 예시
OLD_JSON = "dataset/vision_inspection/annotations"
NEW_JSON = "dataset/vision_inspection/annotations_v2" # 새 폴더
PROCESSED_IMG = "dataset/vision_inspection/processed_images"

upgrade_json_version(OLD_JSON, NEW_JSON, PROCESSED_IMG)