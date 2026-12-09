import os
import json
import random
from typing import List, Dict, Any
# 위에서 정의하신 어댑터 함수들이 adapter.py에 있다고 가정합니다.
from adapter import adapt_for_binary_defect_classifier

class PhysicalAIDatasetBuilder:
    def __init__(self, json_dir: str):
        self.json_dir = json_dir
        self.all_samples = []

    def load_and_adapt(self):
        """JSON 파일을 읽어서 어댑터를 적용합니다."""
        json_files = [f for f in os.listdir(self.json_dir) if f.endswith('.json')]
        print(f"📦 총 {len(json_files)}개의 메타데이터 발견.")

        for file_name in json_files:
            path = os.path.join(self.json_dir, file_name)
            with open(path, 'r', encoding='utf-8') as f:
                raw_sample = json.load(f)
            
            # 비전 검사용 어댑터 적용
            adapted_data = adapt_for_binary_defect_classifier(raw_sample)
            self.all_samples.append(adapted_data)
        
        print(f"✅ {len(self.all_samples)}개의 샘플 변환 완료.")

    def build_split(self, train_ratio: float = 0.8):
        """데이터를 Train과 Validation 셋으로 나눕니다."""
        random.shuffle(self.all_samples)
        
        split_idx = int(len(self.all_samples) * train_ratio)
        train_set = self.all_samples[:split_idx]
        val_set = self.all_samples[split_idx:]
        
        return train_set, val_set

# --- 실행 예시 ---
if __name__ == "__main__":
    JSON_V2_DIR = "dataset/vision_inspection/annotations_v2"
    
    builder = PhysicalAIDatasetBuilder(JSON_V2_DIR)
    
    # 1. 어댑터를 통해 데이터 변환
    builder.load_and_adapt()
    
    # 2. 8:2 비율로 데이터 분할
    train_data, val_data = builder.build_split(train_ratio=0.8)
    
    print("-" * 30)
    print(f"🚀 학습 준비 완료!")
    print(f"Train 데이터: {len(train_data)}개")
    print(f"Val 데이터: {len(val_data)}개")
    
    # 3. 첫 번째 데이터 구조 확인 (디버깅용)
    if train_data:
        print("\n[Sample 구조 확인]")
        print(f"이미지 경로: {train_data[0]['image_paths']}")
        print(f"라벨 (0:정상, 1:불량): {train_data[0]['label']}")