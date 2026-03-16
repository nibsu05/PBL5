import os
import shutil
import random

def split_data(src_dir, dest_dir, train_ratio=0.7, valid_ratio=0.15, test_ratio=0.15):
    random.seed(42)
    
    classes = ['cardboard', 'glass', 'metal', 'paper', 'plastic', 'trash']
    splits = ['train', 'valid', 'test']
    
    # Create directories
    for split in splits:
        for cls in classes:
            os.makedirs(os.path.join(dest_dir, split, cls), exist_ok=True)
            
    # Process each class
    for cls in classes:
        cls_dir = os.path.join(src_dir, cls)
        if not os.path.exists(cls_dir):
            print(f"Directory not found: {cls_dir}")
            continue
            
        images = [f for f in os.listdir(cls_dir) if f.lower().endswith(('.png', '.jpg', '.jpeg'))]
        random.shuffle(images)
        
        n_total = len(images)
        n_train = int(n_total * train_ratio)
        n_valid = int(n_total * valid_ratio)
        
        train_images = images[:n_train]
        valid_images = images[n_train:n_train+n_valid]
        test_images = images[n_train+n_valid:]
        
        print(f"Class {cls}: Total={n_total}, Train={len(train_images)}, Valid={len(valid_images)}, Test={len(test_images)}")
        
        for img in train_images:
            shutil.copy2(os.path.join(cls_dir, img), os.path.join(dest_dir, 'train', cls, img))
            
        for img in valid_images:
            shutil.copy2(os.path.join(cls_dir, img), os.path.join(dest_dir, 'valid', cls, img))
            
        for img in test_images:
            shutil.copy2(os.path.join(cls_dir, img), os.path.join(dest_dir, 'test', cls, img))

if __name__ == "__main__":
    src_dir = r"c:\Users\Admin\Desktop\pbl5\data\Garbage classification\Garbage classification"
    dest_dir = r"c:\Users\Admin\Desktop\pbl5\data"
    
    # Just in case there are nested "Garbage classification" folders
    if not os.path.exists(src_dir):
        src_dir = r"c:\Users\Admin\Desktop\pbl5\data\Garbage classification"
        
    print(f"Using source directory: {src_dir}")
    print(f"Using destination directory: {dest_dir}")
    
    split_data(src_dir, dest_dir)
    print("Data splitting complete!")
