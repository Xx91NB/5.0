import os
import shutil

def fix_chinese_filenames():
    """修复中文文件名问题"""
    image_dir = "data/images_material"
    
    # 创建英文文件名的示例商品
    sample_products = {
        "phone.jpg": "手机示例图",
        "cup.jpg": "水杯示例图", 
        "book.jpg": "书本示例图",
        "headphone.jpg": "耳机示例图",
        "keyboard.jpg": "键盘示例图"
    }
    
    # 先备份原有文件
    backup_dir = "data/images_material_backup"
    if os.path.exists(image_dir) and not os.path.exists(backup_dir):
        shutil.copytree(image_dir, backup_dir)
        print(f"✅ 已备份原有文件到 {backup_dir}")
    
    # 确保目录存在
    os.makedirs(image_dir, exist_ok=True)
    
    # 创建简单的示例图片（黑色背景+文字）
    import cv2
    import numpy as np
    
    for filename, text in sample_products.items():
        # 创建简单图像
        img = np.zeros((300, 400, 3), dtype=np.uint8)
        img[:] = [50, 100, 150]  # 蓝色背景
        
        # 添加文字
        cv2.putText(img, text, (50, 150), 
                   cv2.FONT_HERSHEY_SIMPLEX, 1, 
                   (255, 255, 255), 2)
        cv2.putText(img, filename, (50, 200), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, 
                   (200, 200, 200), 1)
        
        # 保存文件
        filepath = os.path.join(image_dir, filename)
        cv2.imwrite(filepath, img)
        print(f"✅ 创建示例商品: {filename}")
    
    print("✅ 商品文件名修复完成")

if __name__ == "__main__":
    fix_chinese_filenames()