# Optimized Ship Detection Model Training Code
# This script is optimized for faster training while maintaining accuracy

import os
import yaml
import torch
from ultralytics import YOLO
from pathlib import Path
import psutil
import multiprocessing

class OptimizedShipModelTrainer:
    def __init__(self):
        # Define ship classes based on your dataset
        self.ship_classes = [
            'Aircraft Carrier', 'Bulkers', 'Car Carrier', 'Container Ship',
            'Cruise', 'Destroyer (DDG)', 'Recreational', 'Sailboat',
            'Submarine', 'Tugboat'
        ]
        
        # Auto-detect optimal settings
        self.device = 'cuda' if torch.cuda.is_available() else 'cpu'
        self.num_workers = min(8, multiprocessing.cpu_count())  # Optimal worker count
        self.optimal_batch_size = self._calculate_optimal_batch_size()
        
        print(f"Device: {self.device}")
        print(f"CPU cores: {multiprocessing.cpu_count()}")
        print(f"Optimal workers: {self.num_workers}")
        print(f"Suggested batch size: {self.optimal_batch_size}")
    
    def _calculate_optimal_batch_size(self):
        """Calculate optimal batch size based on available GPU memory"""
        if self.device == 'cuda' and torch.cuda.is_available():
            gpu_memory_gb = torch.cuda.get_device_properties(0).total_memory / 1024**3
            if gpu_memory_gb >= 8:
                return 32  # High-end GPU
            elif gpu_memory_gb >= 4:
                return 16  # Mid-range GPU
            else:
                return 8   # Low VRAM GPU
        else:
            ram_gb = psutil.virtual_memory().total / 1024**3
            if ram_gb >= 16:
                return 8   # Sufficient RAM
            else:
                return 4   # Limited RAM
    
    def create_dataset_yaml(self, dataset_path, output_yaml='ship_dataset.yaml'):
        """Create dataset.yaml file for YOLO training"""
        
        # Verify dataset structure
        train_images = os.path.join(dataset_path, 'train', 'images')
        train_labels = os.path.join(dataset_path, 'train', 'labels')
        val_images = os.path.join(dataset_path, 'valid', 'images')
        val_labels = os.path.join(dataset_path, 'valid', 'labels')
        
        if not all(os.path.exists(path) for path in [train_images, train_labels, val_images, val_labels]):
            print("ERROR: Dataset structure is incorrect!")
            print("Expected structure:")
            print("dataset_path/")
            print("├── train/")
            print("│   ├── images/")
            print("│   └── labels/")
            print("└── valid/")
            print("    ├── images/")
            print("    └── labels/")
            return None
        
        # Create dataset configuration
        dataset_config = {
            'path': os.path.abspath(dataset_path),
            'train': 'train/images',
            'val': 'valid/images',
            'nc': len(self.ship_classes),
            'names': {i: name for i, name in enumerate(self.ship_classes)}
        }
        
        # Save configuration to YAML file
        with open(output_yaml, 'w') as f:
            yaml.dump(dataset_config, f, default_flow_style=False)
        
        print(f"Dataset configuration saved to {output_yaml}")
        
        # Print dataset statistics
        train_image_count = len([f for f in os.listdir(train_images) if f.lower().endswith(('.jpg', '.jpeg', '.png'))])
        val_image_count = len([f for f in os.listdir(val_images) if f.lower().endswith(('.jpg', '.jpeg', '.png'))])
        
        print(f"Training images: {train_image_count}")
        print(f"Validation images: {val_image_count}")
        
        return output_yaml
    
    def train_fast_model(self, dataset_yaml, model_name='fast_ship_detection', 
                        epochs=50, img_size=416, batch_size=None):
        """
        Fast training configuration with optimized settings
        
        Key optimizations:
        - Smaller image size (416 vs 640)
        - Reduced epochs with early stopping
        - Optimized augmentation settings
        - Better learning rate schedule
        - Efficient data loading
        """
        
        if not os.path.exists(dataset_yaml):
            print(f"ERROR: Dataset YAML file {dataset_yaml} not found!")
            return None
        
        if batch_size is None:
            batch_size = self.optimal_batch_size
        
        print("="*60)
        print("STARTING OPTIMIZED SHIP DETECTION MODEL TRAINING")
        print("="*60)
        
        # Load pretrained model (YOLOv8n is fastest)
        print("Loading YOLOv8n pretrained model...")
        model = YOLO('yolov8n.pt')
        
        print(f"Optimized training parameters:")
        print(f"- Device: {self.device}")
        print(f"- Epochs: {epochs}")
        print(f"- Image size: {img_size} (reduced for speed)")
        print(f"- Batch size: {batch_size}")
        print(f"- Workers: {self.num_workers}")
        print(f"- Model: {model_name}")
        
        try:
            # Optimized training configuration
            results = model.train(
                data=dataset_yaml,
                epochs=epochs,
                imgsz=img_size,          # Smaller image size for speed
                device=self.device,
                batch=batch_size,
                name=model_name,
                save=True,
                save_period=20,          # Save less frequently
                patience=15,             # Reduced early stopping patience
                workers=self.num_workers, # Optimal worker processes
                project='runs/train',
                exist_ok=True,
                pretrained=True,
                
                # Optimized optimizer settings
                optimizer='AdamW',       # Efficient optimizer
                lr0=0.01,               # Good starting learning rate
                lrf=0.01,               # More aggressive final LR
                momentum=0.937,
                weight_decay=0.0005,
                warmup_epochs=2.0,      # Reduced warmup
                warmup_momentum=0.8,
                cos_lr=True,            # Cosine LR scheduler
                
                # Reduced augmentation for speed
                label_smoothing=0.0,    # Disable for speed
                box=7.5,
                cls=0.5,
                dfl=1.5,
                
                # Streamlined augmentation
                augment=True,
                hsv_h=0.015,
                hsv_s=0.7,
                hsv_v=0.4,
                degrees=0.0,            # No rotation for speed
                translate=0.1,
                scale=0.5,              # Reduced scale augmentation
                shear=0.0,              # Disabled for speed
                perspective=0.0,        # Disabled for speed
                flipud=0.0,             # No vertical flip
                fliplr=0.5,             # Keep horizontal flip
                mosaic=1.0,             # Keep mosaic (efficient)
                mixup=0.0,              # Disable mixup for speed
                copy_paste=0.0,         # Disable copy-paste for speed
                
                # Memory and speed optimizations
                amp=True,               # Enable mixed precision (if supported)
                fraction=1.0,           # Use full dataset
                profile=False,          # Disable profiling
                freeze=None,            # Don't freeze layers
                multi_scale=False,      # Disable multi-scale for speed
                overlap_mask=True,
                mask_ratio=4,
                dropout=0.0,            # No dropout for speed
                val=True,               # Keep validation
                plots=True,             # Generate plots
                verbose=True,
            )
            
            print("="*60)
            print("TRAINING COMPLETED SUCCESSFULLY!")
            print("="*60)
            
            # Save the final model
            final_model_path = f'{model_name}.pt'
            model.save(final_model_path)
            print(f"Final model saved as: {final_model_path}")
            
            # Print results
            print(f"Best model: {results.save_dir}/weights/best.pt")
            print(f"Last model: {results.save_dir}/weights/last.pt")
            
            # Quick validation
            print("\nRunning final validation...")
            val_results = model.val()
            print(f"Validation mAP50: {val_results.box.map50:.4f}")
            print(f"Validation mAP50-95: {val_results.box.map:.4f}")
            
            return model, results
            
        except Exception as e:
            print(f"ERROR during training: {e}")
            return None, None
    
    def train_ultra_fast_model(self, dataset_yaml, model_name='ultra_fast_ship', 
                              epochs=25, img_size=320):
        """
        Ultra-fast training for quick prototyping and testing
        - Even smaller image size (320)
        - Minimal epochs
        - Reduced augmentation
        - Maximum speed settings
        """
        
        print("="*60)
        print("ULTRA-FAST TRAINING MODE")
        print("="*60)
        print("⚠️  This mode prioritizes speed over accuracy")
        print("⚠️  Use for quick testing and prototyping only")
        
        model = YOLO('yolov8n.pt')
        
        try:
            results = model.train(
                data=dataset_yaml,
                epochs=epochs,
                imgsz=img_size,              # Very small for speed
                batch=min(64, self.optimal_batch_size * 2),  # Larger batches if possible
                device=self.device,
                workers=self.num_workers,
                name=model_name,
                save_period=25,              # Save only at end
                patience=10,                 # Early stopping
                
                # Speed-focused settings
                optimizer='SGD',             # Faster than AdamW
                lr0=0.01,
                lrf=0.1,
                warmup_epochs=1.0,           # Minimal warmup
                
                # Minimal augmentation
                augment=False,               # Disable augmentation
                mosaic=0.0,                  # Disable mosaic
                mixup=0.0,
                copy_paste=0.0,
                
                # Other speed optimizations
                amp=True,                    # Mixed precision
                profile=False,
                plots=False,                 # No plots for speed
                val=True,
                verbose=False,               # Less verbose output
            )
            
            print("Ultra-fast training completed!")
            return model, results
            
        except Exception as e:
            print(f"ERROR: {e}")
            return None, None
    
    def resume_training(self, checkpoint_path, additional_epochs=25):
        """Resume training from a checkpoint"""
        print(f"Resuming training from: {checkpoint_path}")
        
        if not os.path.exists(checkpoint_path):
            print(f"Checkpoint not found: {checkpoint_path}")
            return None, None
        
        model = YOLO(checkpoint_path)
        results = model.train(resume=True, epochs=additional_epochs)
        
        return model, results
    
    def export_optimized_model(self, model_path, formats=['onnx', 'torchscript']):
        """Export model to optimized formats"""
        print(f"Exporting model: {model_path}")
        
        if not os.path.exists(model_path):
            print(f"Model not found: {model_path}")
            return
        
        model = YOLO(model_path)
        
        for format_type in formats:
            try:
                exported_path = model.export(format=format_type, optimize=True)
                print(f"Exported to {format_type}: {exported_path}")
            except Exception as e:
                print(f"Failed to export to {format_type}: {e}")

def quick_train():
    """Quick training function for immediate use"""
    trainer = OptimizedShipModelTrainer()
    
    # Update this path to your dataset
    DATASET_PATH = r"F:\Current Project\Ship_detection_and_human_detection\Ships dataset"
    
    print("🚀 Quick Ship Detection Training")
    print("="*50)
    
    # Create dataset config
    dataset_yaml = trainer.create_dataset_yaml(DATASET_PATH)
    if dataset_yaml is None:
        return
    
    # Fast training
    model, results = trainer.train_fast_model(
        dataset_yaml=dataset_yaml,
        epochs=30,          # Reduced from 100
        img_size=416,       # Reduced from 640
    )
    
    if model:
        print(f"\n✅ Training completed!")
        print(f"📁 Model saved in: runs/train/fast_ship_detection/weights/")
        print(f"🎯 Use best.pt for inference")

def ultra_quick_train():
    """Ultra-quick training for testing"""
    trainer = OptimizedShipModelTrainer()
    
    DATASET_PATH = r"F:\Current Project\Ship_detection_and_human_detection\Ships dataset"
    
    dataset_yaml = trainer.create_dataset_yaml(DATASET_PATH)
    if dataset_yaml is None:
        return
    
    # Ultra-fast training
    model, results = trainer.train_ultra_fast_model(
        dataset_yaml=dataset_yaml,
        epochs=15,          # Very few epochs
        img_size=320,       # Very small images
    )

if __name__ == "__main__":
    # Choose your training mode:
    
    # 1. Quick training (recommended)
    quick_train()
    
    # 2. Ultra-quick training (for testing only)
    # ultra_quick_train()
    
    # 3. Manual configuration
    # trainer = OptimizedShipModelTrainer()
    # dataset_yaml = trainer.create_dataset_yaml("path/to/dataset")
    # model, results = trainer.train_fast_model(dataset_yaml, epochs=20, img_size=320)