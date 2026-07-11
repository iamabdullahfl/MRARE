import os
import random
from collections import defaultdict
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.utils.data import Dataset, DataLoader
from app.models import Item, Interaction

class TripletDataset(Dataset):
    def __init__(self, db_session, num_negatives=1):
        self.db_session = db_session
        self.num_negatives = num_negatives
        self.triplets = []

        all_interactions = self.db_session.query(Interaction).all()
        all_item_ids = [item_id for (item_id,) in self.db_session.query(Item.id).all()]
        
        if not all_item_ids:
            raise ValueError("The items table is empty. Cannot sample negatives.")

        user_positives = defaultdict(set)
        for interaction in all_interactions:
            if interaction.item_id is not None:
                user_positives[interaction.user_id].add(interaction.item_id)

        max_attempts = 50
        for interaction in all_interactions:
            u_id = interaction.user_id
            pos_id = interaction.item_id
            
            if pos_id is None:
                continue

            pos_set = user_positives[u_id]
            if len(pos_set) >= len(all_item_ids):
                continue

            for _ in range(self.num_negatives):
                for attempt in range(max_attempts):
                    neg_id = random.choice(all_item_ids)
                    if neg_id not in pos_set:
                        self.triplets.append((u_id, pos_id, neg_id))
                        break

    def __len__(self):
        return len(self.triplets)

    def __getitem__(self, idx):
        u_id, pos_id, neg_id = self.triplets[idx]
        return (
            torch.tensor(u_id, dtype=torch.long),
            torch.tensor(pos_id, dtype=torch.long),
            torch.tensor(neg_id, dtype=torch.long)
        )

class MRARETrainer:
    def __init__(self, embedder, db_session, config):
        self.embedder = embedder
        self.db_session = db_session
        self.config = config
        
        self.device = torch.device(config.get("device", "cuda" if torch.cuda.is_available() else "cpu"))
        self.embedder.to(self.device)
        
        dataset = TripletDataset(self.db_session, num_negatives=config.get("num_negatives", 1))
        self.dataloader = DataLoader(
            dataset, 
            batch_size=config.get("batch_size", 32), 
            shuffle=True,
            num_workers=config.get("num_workers", 0)
        )
        
        self.optimizer = torch.optim.AdamW(
            self.embedder.parameters(), 
            lr=config.get("lr", 1e-4), 
            weight_decay=config.get("weight_decay", 1e-2)
        )
        
        self.bpr_weight = config.get("bpr_weight", 1.0)
        self.infonce_weight = config.get("infonce_weight", 1.0)
        self.temperature = config.get("temperature", 0.07)
        self.checkpoint_dir = config.get("checkpoint_dir", "checkpoints")

    def compute_bpr_loss(self, user_emb, pos_emb, neg_emb):
        pos_score = torch.sum(user_emb * pos_emb, dim=1)
        neg_score = torch.sum(user_emb * neg_emb, dim=1)
        loss = -torch.mean(F.logsigmoid(pos_score - neg_score))
        return loss

    def compute_infonce_loss(self, user_emb, pos_emb):
        logits = torch.matmul(user_emb, pos_emb.T) / self.temperature
        labels = torch.arange(user_emb.size(0), device=self.device)
        loss = F.cross_entropy(logits, labels)
        return loss

    def _fetch_item_map(self, item_ids):
        unique_ids = list(set(item_ids.tolist()))
        items = self.db_session.query(Item).filter(Item.id.in_(unique_ids)).all()
        return {item.id: item for item in items}

    def _prepare_from_map(self, item_ids, item_map):
        titles, descriptions, image_paths = [], [], []
        for i_id in item_ids.tolist():
            item = item_map.get(i_id)
            if item:
                titles.append(item.title or "")
                descriptions.append(item.description or "")
                image_paths.append(item.image_path or "")
            else:
                titles.append("")
                descriptions.append("")
                image_paths.append("")
        return titles, descriptions, image_paths

    def train_epoch(self, epoch):
        self.embedder.train()
        total_epoch_loss = 0.0
        steps = 0
        
        for user_ids, pos_ids, neg_ids in self.dataloader:
            user_ids = user_ids.to(self.device)
            
            all_item_ids = torch.cat([pos_ids, neg_ids])
            item_map = self._fetch_item_map(all_item_ids)
            
            pos_titles, pos_descs, pos_images = self._prepare_from_map(pos_ids, item_map)
            neg_titles, neg_descs, neg_images = self._prepare_from_map(neg_ids, item_map)
            
            user_emb = self.embedder.encode_users(user_ids)
            pos_emb = self.embedder.encode_items(pos_titles, pos_descs, pos_images)
            neg_emb = self.embedder.encode_items(neg_titles, neg_descs, neg_images)
            
            bpr_loss = self.compute_bpr_loss(user_emb, pos_emb, neg_emb)
            infonce_loss = self.compute_infonce_loss(user_emb, pos_emb)
            
            total_loss = (self.bpr_weight * bpr_loss) + (self.infonce_weight * infonce_loss)
            
            self.optimizer.zero_grad()
            total_loss.backward()
            self.optimizer.step()
            
            total_epoch_loss += total_loss.item()
            steps += 1
            
        return total_epoch_loss / max(steps, 1)

    def save_checkpoint(self, epoch, loss):
        if not os.path.exists(self.checkpoint_dir):
            os.makedirs(self.checkpoint_dir)
            
        checkpoint_path = os.path.join(self.checkpoint_dir, f"mrare_epoch_{epoch}.pt")
        torch.save({
            'epoch': epoch,
            'model_state_dict': self.embedder.state_dict(),
            'optimizer_state_dict': self.optimizer.state_dict(),
            'loss': loss,
        }, checkpoint_path)