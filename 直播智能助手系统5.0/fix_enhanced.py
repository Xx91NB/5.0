import os
import sys

def fix_enhanced_main():
    """修复enhanced_main.py中的问题"""
    file_path = "enhanced_main.py"
    
    if not os.path.exists(file_path):
        print(f"❌ 文件不存在: {file_path}")
        return
    
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # 查找realtime_mode函数
    if "def realtime_mode(args):" in content:
        print("✅ 找到realtime_mode函数")
        
        # 在函数开头添加模板路径定义
        new_content = content.replace(
            "def realtime_mode(args):\n    \"\"\"实时多模态匹配模式\"\"\"\n    print(\"\\n============================================================\")\n    print(\"        🎥 实时多模态直播模式\")\n    print(\"============================================================\")\n    \n    # 初始化增强版协调器",
            '''def realtime_mode(args):
    """实时多模态匹配模式"""
    print("\n============================================================")
    print("        🎥 实时多模态直播模式")
    print("============================================================")
    
    # 修复：确保templates_path已定义
    templates_path = "data/images_material"
    if hasattr(args, 'templates') and args.templates:
        templates_path = args.templates
    
    print(f"📁 使用商品模板路径: {templates_path}")
    
    # 检查模板路径是否存在
    if not os.path.exists(templates_path):
        print(f"❌ 模板路径不存在: {templates_path}")
        print("请确保商品图片存放在 data/images_material/ 目录中")
        return
    
    # 初始化增强版协调器'''
        )
        
        # 保存修复后的文件
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(new_content)
        
        print("✅ 已修复 enhanced_main.py")
    else:
        print("❌ 未找到realtime_mode函数，请检查文件结构")

def check_directories():
    """检查必要的目录"""
    required_dirs = [
        "data/images_material",
        "data/videos",
        "config"
    ]
    
    for dir_path in required_dirs:
        if os.path.exists(dir_path):
            print(f"✅ 目录存在: {dir_path}")
            
            # 列出目录内容
            if os.path.isdir(dir_path):
                files = os.listdir(dir_path)
                if files:
                    print(f"   包含文件: {', '.join(files[:5])}{'...' if len(files) > 5 else ''}")
                else:
                    print(f"   目录为空")
        else:
            print(f"❌ 目录不存在: {dir_path}")
            os.makedirs(dir_path, exist_ok=True)
            print(f"   已创建目录")

def create_sample_images():
    """创建示例图片（如果没有的话）"""
    image_dir = "data/images_material"
    os.makedirs(image_dir, exist_ok=True)
    
    # 检查是否有图片
    image_files = [f for f in os.listdir(image_dir) if f.lower().endswith(('.jpg', '.jpeg', '.png', '.bmp'))]
    
    if not image_files:
        print("📸 创建示例商品图片...")
        
        # 创建简单的示例图片
        import cv2
        import numpy as np
        
        samples = [
            ("手机", "phone.jpg", [100, 150, 200]),
            ("水杯", "cup.jpg", [200, 100, 50]),
            ("书本", "book.jpg", [50, 200, 150]),
            ("耳机", "headphone.jpg", [200, 50, 200]),
            ("键盘", "keyboard.jpg", [150, 200, 100])
        ]
        
        for name, filename, color in samples:
            img = np.zeros((300, 400, 3), dtype=np.uint8)
            img[:] = color
            
            # 添加文字
            cv2.putText(img, name, (100, 150), 
                       cv2.FONT_HERSHEY_SIMPLEX, 2, 
                       (255, 255, 255), 3)
            cv2.putText(img, "示例图", (120, 200), 
                       cv2.FONT_HERSHEY_SIMPLEX, 1, 
                       (200, 200, 200), 2)
            
            filepath = os.path.join(image_dir, filename)
            cv2.imwrite(filepath, img)
            print(f"✅ 创建: {filename}")
        
        print("✅ 示例图片创建完成")
    else:
        print(f"✅ 已有 {len(image_files)} 张图片")

if __name__ == "__main__":
    print("🔧 修复增强版系统...")
    print("=" * 50)
    
    fix_enhanced_main()
    print()
    
    print("📁 检查目录结构...")
    print("-" * 30)
    check_directories()
    print()
    
    print("📸 检查商品图片...")
    print("-" * 30)
    create_sample_images()
    print()
    
    print("🎉 修复完成！")
    print("现在可以尝试重新运行增强版系统。")