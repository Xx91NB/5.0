# test_system.py
import sys
import os
import cv2
import numpy as np

def test_opencv():
    """测试OpenCV"""
    print("🧪 测试 OpenCV...")
    try:
        version = cv2.__version__
        print(f"✅ OpenCV 版本: {version}")
        return True
    except Exception as e:
        print(f"❌ OpenCV 测试失败: {e}")
        return False

def test_camera():
    """测试摄像头"""
    print("\n🧪 测试摄像头...")
    available_cameras = []
    
    for i in range(0, 5):
        cap = cv2.VideoCapture(i)
        if cap.isOpened():
            available_cameras.append(i)
            width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            fps = cap.get(cv2.CAP_PROP_FPS)
            print(f"✅ 摄像头 {i}: {width}x{height} @ {fps:.1f} FPS")
            cap.release()
        else:
            print(f"❌ 摄像头 {i}: 不可用")
    
    if available_cameras:
        print(f"📊 可用摄像头: {available_cameras}")
        return available_cameras[0]
    else:
        print("❌ 没有可用的摄像头")
        return -1

def test_image_io():
    """测试图像读写"""
    print("\n🧪 测试图像读写...")
    
    # 创建测试图像
    test_img = np.zeros((100, 100, 3), dtype=np.uint8)
    test_img[:] = [100, 150, 200]  # 蓝色
    
    # 保存测试图像
    test_dir = "data/test"
    os.makedirs(test_dir, exist_ok=True)
    test_path = os.path.join(test_dir, "test_image.jpg")
    
    try:
        cv2.imwrite(test_path, test_img)
        print(f"✅ 图像保存: {test_path}")
        
        # 读取图像
        loaded_img = cv2.imread(test_path)
        if loaded_img is not None:
            print(f"✅ 图像读取: {loaded_img.shape}")
            return True
        else:
            print("❌ 图像读取失败")
            return False
    except Exception as e:
        print(f"❌ 图像IO测试失败: {e}")
        return False

def test_feature_detection():
    """测试特征检测"""
    print("\n🧪 测试特征检测...")
    
    try:
        # 创建测试图像
        img = np.zeros((200, 200, 3), dtype=np.uint8)
        img[50:150, 50:150] = [255, 255, 255]  # 白色矩形
        
        # 创建检测器
        detector = cv2.ORB_create(nfeatures=100)
        
        # 转换为灰度
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        # 检测特征
        keypoints, descriptors = detector.detectAndCompute(gray, None)
        
        if descriptors is not None:
            print(f"✅ 特征检测成功: {len(keypoints)} 个关键点")
            print(f"   描述符形状: {descriptors.shape}")
            return True
        else:
            print("❌ 特征检测失败")
            return False
    except Exception as e:
        print(f"❌ 特征检测测试失败: {e}")
        return False

def main():
    """主测试函数"""
    print("="*60)
    print("🧪 系统组件测试")
    print("="*60)
    
    tests = [
        ("OpenCV", test_opencv),
        ("摄像头", test_camera),
        ("图像IO", test_image_io),
        ("特征检测", test_feature_detection)
    ]
    
    results = []
    for test_name, test_func in tests:
        print(f"\n[{test_name}]")
        result = test_func()
        results.append((test_name, result))
    
    # 总结结果
    print("\n" + "="*60)
    print("📊 测试结果总结")
    print("="*60)
    
    for test_name, result in results:
        status = "✅ 通过" if result else "❌ 失败"
        print(f"{test_name}: {status}")
    
    # 提供建议
    passed_count = sum(1 for _, result in results if result)
    if passed_count == len(results):
        print("\n🎉 所有测试通过！系统可以正常运行。")
        print("\n建议下一步:")
        print("1. 运行 start_enhanced.bat 启动增强版系统")
        print("2. 将您的商品图片放到 data/images_material/ 目录")
    else:
        print(f"\n⚠️  {passed_count}/{len(results)} 项测试通过")
        print("\n需要修复的问题:")
        for test_name, result in results:
            if not result:
                print(f"  • {test_name} 测试失败")
        
        print("\n建议:")
        print("1. 确保已安装 OpenCV: pip install opencv-python")
        print("2. 检查摄像头连接")
        print("3. 确保有写入权限")

if __name__ == "__main__":
    main()