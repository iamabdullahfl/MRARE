import os
import torch
import torch.nn as nn
import torch.nn.functional as F
from transformers import AutoModel, AutoTokenizer
from torchvision.models import resnet50, ResNet50_Weights
from PIL import Image
import torchvision.transforms as transforms

class MRAREEmbedder(nn.Module):
    def __init__(self, config):
        super().__init__()
        self.config = config
        self.device = torch.device(config.get("device", "cuda" if torch.cuda.is_available() else "cpu"))
        
        text_model_name = config.get("text_model", "bert-base-uncased")
        self.tokenizer = AutoTokenizer.from_pretrained(text_model_name)
        self.text_encoder = AutoModel.from_pretrained(text_model_name)
        
        self.image_encoder = resnet50(weights=ResNet50_Weights.DEFAULT)
        self.image_encoder.fc = nn.Identity()
        
        self.text_projection = nn.Linear(768, 256)
        self.image_projection = nn.Linear(2048, 256)
        self.fusion_layer = nn.Linear(512, 256)
        
        num_users = config.get("num_users", 10000)
        self.user_embedding = nn.Embedding(num_users, 256)
        
        self.image_transform = transforms.Compose([
            transforms.Resize((224, 224)),
            transforms.ToTensor(),
            transforms.Normalize(
                mean=[0.485, 0.456, 0.406],
                std=[0.229, 0.224, 0.225]
            )
        ])

    def encode_users(self, user_ids):
        user_raw = self.user_embedding(user_ids)
        return F.normalize(user_raw, p=2, dim=1)

    def _process_text(self, titles, descriptions):
        texts = [f"{t} {d}".strip() for t, d in zip(titles, descriptions)]
        inputs = self.tokenizer(
            texts,
            padding=True,
            truncation=True,
            max_length=self.config.get("max_text_length", 128),
            return_tensors="pt"
        )
        return {k: v.to(self.device) for k, v in inputs.items()}

    def _process_images(self, image_paths):
        tensors = []
        fallback_tensor = torch.zeros(3, 224, 224)
        
        for path in image_paths:
            try:
                if path and os.path.exists(path):
                    img = Image.open(path).convert("RGB")
                    tensors.append(self.image_transform(img))
                else:
                    tensors.append(fallback_tensor)
            except Exception:
                tensors.append(fallback_tensor)
                
        return torch.stack(tensors).to(self.device)

    def encode_items(self, titles, descriptions, image_paths):
        text_inputs = self._process_text(titles, descriptions)
        text_outputs = self.text_encoder(**text_inputs)
        text_cls = text_outputs.last_hidden_state[:, 0, :]
        text_features = self.text_projection(text_cls)
        
        image_inputs = self._process_images(image_paths)
        image_raw = self.image_encoder(image_inputs)
        image_features = self.image_projection(image_raw)
        
        fused = torch.cat([text_features, image_features], dim=1)
        item_raw = self.fusion_layer(fused)
        
        return F.normalize(item_raw, p=2, dim=1)