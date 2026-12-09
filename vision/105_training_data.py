import os
import json
import random
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import Dataset, DataLoader
from torchvision import transforms, models
from PIL import Image
from datetime import datetime

# ==========================================
# 1. Adapter & Schema Logic (데이터 통역사)
# ==========================================
def adapt_for_binary_defect_classifier(sample):
    """원본 JSON을 학습용 딕셔너리로 변환"""
    step = sample["step"]
    objects = sample.get("objects", [])
    label = 1 if objects and objects[0].get("is_defective") else 0

    return {
        "image_paths": step["observation"]["image_paths"],
        "label": label,
        "sample_id": sample["sample_id"]
    }

# ==========================================
# 2. PyTorch Dataset (데이터 공급자)
# ==========================================
class DualCamDataset(Dataset):
    def __init__(self, adapted_samples, transform=None):
        self.samples = adapted_samples
        self.transform = transform

    def __len__(self):
        return len(self.samples)

    def __getitem__(self, idx):
        sample = self.samples[idx]
        img_paths = sample['image_paths']
        
        # 듀얼 카메라 이미지 로드 (Top & Side)
        img_top = Image.open(img_paths[0]).convert('RGB')
        img_side = Image.open(img_paths[1]).convert('RGB')
        
        # 가로로 이어붙여서 하나의 이미지로 만듦 (Early Fusion)
        combined_img = Image.new('RGB', (img_top.width + img_side.width, img_top.height))
        combined_img.paste(img_top, (0, 0))
        combined_img.paste(img_side, (img_top.width, 0))

        label = sample['label']
        if self.transform:
            combined_img = self.transform(combined_img)

        return combined_img, torch.tensor(label, dtype=torch.long)

# ==========================================
# 3. Main Training Logic
# ==========================================
def run_training():
    # --- 설정 영역 ---
    JSON_DIR = "dataset/vision_inspection/annotations_v2"
    MODEL_SAVE_PATH = "vision_inspection_model.pth"
    BATCH_SIZE = 16
    EPOCHS = 30
    LEARNING_RATE = 0.0001
    
    # --- 데이터 준비 (RAM 로드 및 어댑팅) ---
    all_adapted = []
    json_files = [f for f in os.listdir(JSON_DIR) if f.endswith('.json')]
    
    print(f"📦 데이터 로드 중: {len(json_files)}개 파일 발견")
    for f_name in json_files:
        with open(os.path.join(JSON_DIR, f_name), 'r', encoding='utf-8') as f:
            raw = json.load(f)
            all_adapted.append(adapt_for_binary_defect_classifier(raw))
    
    # Train/Val Split (80:20)
    random.shuffle(all_adapted)
    split_idx = int(len(all_adapted) * 0.8)
    train_samples = all_adapted[:split_idx]
    val_samples = all_adapted[split_idx:]

    # 전처리 설정 (224x224 두 장이 합쳐졌으므로 448x224로 리사이즈)
    data_transform = transforms.Compose([
        transforms.Resize((224, 448)),
        transforms.ToTensor(),
        transforms.RandomHorizontalFlip(), # 좌우 반전
        transforms.ColorJitter(brightness=0.2, contrast=0.2), # 밝기/대비 변화 (조명 노이즈 대응)
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
    ])

    train_loader = DataLoader(DualCamDataset(train_samples, data_transform), batch_size=BATCH_SIZE, shuffle=True)
    val_loader = DataLoader(DualCamDataset(val_samples, data_transform), batch_size=BATCH_SIZE)

    # --- 모델 생성 (ResNet18 전이학습) ---
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(device)
    model = models.resnet18(weights=models.ResNet18_Weights.DEFAULT)
    model.fc = nn.Linear(model.fc.in_features, 2) # Binary: Normal vs Defect
    model = model.to(device)

    criterion = nn.CrossEntropyLoss()
    optimizer = optim.Adam(model.parameters(), lr=LEARNING_RATE)

    print(f"🚀 학습 시작 (장치: {device})")
    
    for epoch in range(EPOCHS):
        model.train()
        total_loss = 0
        for images, labels in train_loader:
            images, labels = images.to(device), labels.to(device)
            
            optimizer.zero_grad()
            outputs = model(images)
            loss = criterion(outputs, labels)
            loss.backward()
            optimizer.step()
            total_loss += loss.item()

        # 검증 (Validation)
        model.eval()
        correct = 0
        with torch.no_grad():
            for images, labels in val_loader:
                images, labels = images.to(device), labels.to(device)
                outputs = model(images)
                _, predicted = torch.max(outputs, 1)
                correct += (predicted == labels).sum().item()

        acc = 100 * correct / len(val_samples)
        print(f"Epoch [{epoch+1}/{EPOCHS}] Loss: {total_loss/len(train_loader):.4f} | Val Acc: {acc:.2f}%")

    # --- 저장 ---
    torch.save(model.state_dict(), MODEL_SAVE_PATH)
    print(f"✅ 학습 완료! 모델 저장됨: {MODEL_SAVE_PATH}")

if __name__ == "__main__":
    run_training()