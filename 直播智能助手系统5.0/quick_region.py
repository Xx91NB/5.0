# quick_region.py
"""
快速区域选择 - 预定义常用区域
"""
import os
import sys
import cv2
import numpy as np
import json
from pathlib import Path

# 添加到系统路径，以便导入 region_assistant 中的类
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

class QuickRegionSelector:
    """快速区域选择器"""
    
    def __init__(self):
        self.regions_file = "config/quick_regions.json"
        self.regions = self.load_regions()
        
        # 预定义一些常用区域（如果配置文件不存在）
        if not self.regions:
            self.regions = {
                "视频播放器": {"x": 100, "y": 100, "width": 800, "height": 600},
                "商品详情区": {"x": 300, "y": 200, "width": 400, "height": 300},
                "直播画面": {"x": 0, "y": 0, "width": 1920, "height": 1080}
            }
            self.save_regions()
    
    def load_regions(self):
        """加载区域配置"""
        if os.path.exists(self.regions_file):
            try:
                with open(self.regions_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except:
                return {}
        return {}
    
    def save_regions(self):
        """保存区域配置"""
        os.makedirs(os.path.dirname(self.regions_file), exist_ok=True)
        with open(self.regions_file, 'w', encoding='utf-8') as f:
            json.dump(self.regions, f, ensure_ascii=False, indent=2)
    
    def show_menu(self):
        """显示菜单"""
        print("\n" + "="*60)
        print("🚀 快速区域选择")
        print("="*60)
        
        print("\n📁 可用区域:")
        for i, (name, region) in enumerate(self.regions.items(), 1):
            print(f"  {i}. {name} - ({region['x']}, {region['y']}, "
                  f"{region['width']}, {region['height']})")
        
        print("\n0. 手动选择新区域")
        print("q. 退出")
        print("="*60)
    
    def capture_region(self, region_dict):
        """捕获指定区域"""
        try:
            import mss
            with mss.mss() as sct:
                monitor = {
                    "left": region_dict["x"],
                    "top": region_dict["y"],
                    "width": region_dict["width"],
                    "height": region_dict["height"]
                }
                screenshot = sct.grab(monitor)
                img = np.array(screenshot)
                
                if img.shape[2] == 4:
                    img = cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)
                
                return img
        except:
            # 备用方法
            from PIL import ImageGrab
            screenshot = ImageGrab.grab(bbox=(
                region_dict["x"], 
                region_dict["y"], 
                region_dict["x"] + region_dict["width"], 
                region_dict["y"] + region_dict["height"]
            ))
            img = cv2.cvtColor(np.array(screenshot), cv2.COLOR_RGB2BGR)
            return img
    
    def preview_region(self, region_name, region_dict):
        """预览区域"""
        print(f"\n👀 预览区域: {region_name}")
        print(f"   位置: ({region_dict['x']}, {region_dict['y']})")
        print(f"   大小: {region_dict['width']}x{region_dict['height']}")
        
        # 捕获区域
        img = self.capture_region(region_dict)
        
        if img is not None:
            # 显示区域信息
            display_img = img.copy()
            height, width = img.shape[:2]
            
            cv2.putText(display_img, region_name, (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
            cv2.putText(display_img, f"{width}x{height}", (10, 70),
                       cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
            
            cv2.imshow(f"预览: {region_name}", display_img)
            cv2.waitKey(0)
            cv2.destroyAllWindows()
    
    def edit_region(self, region_name):
        """编辑区域"""
        if region_name in self.regions:
            print(f"\n✏️  编辑区域: {region_name}")
            print("当前值:", self.regions[region_name])
            
            try:
                x = int(input("新 X 坐标: ") or self.regions[region_name]["x"])
                y = int(input("新 Y 坐标: ") or self.regions[region_name]["y"])
                width = int(input("新宽度: ") or self.regions[region_name]["width"])
                height = int(input("新高度: ") or self.regions[region_name]["height"])
                
                self.regions[region_name] = {"x": x, "y": y, "width": width, "height": height}
                self.save_regions()
                print("✅ 区域已更新")
            except ValueError:
                print("❌ 输入无效")
        else:
            print("❌ 区域不存在")
    
    def add_new_region(self):
        """添加新区域"""
        print("\n➕ 添加新区域")
        
        # 需要从 region_assistant 导入 RegionSelector
        try:
            from region_assistant import RegionSelector
            selector = RegionSelector()
            
            # 捕获屏幕并选择区域
            screen_img, _ = selector.capture_screen()
            if screen_img is None:
                print("❌ 无法捕获屏幕")
                return
            
            region = selector.select_region_from_screen(screen_img)
            
            if region:
                region_name = input("输入区域名称: ").strip()
                if region_name:
                    x, y, w, h = region
                    self.regions[region_name] = {"x": x, "y": y, "width": w, "height": h}
                    self.save_regions()
                    print(f"✅ 已添加区域: {region_name}")
            else:
                print("⏹️ 取消添加")
        except ImportError:
            print("❌ 需要先运行 region_assistant.py 创建区域")

def main():
    """主函数"""
    selector = QuickRegionSelector()
    
    while True:
        selector.show_menu()
        
        choice = input("\n请选择 (0-{}, q): ".format(len(selector.regions)))
        
        if choice == 'q':
            print("退出")
            break
        
        elif choice == '0':
            # 手动选择新区域
            selector.add_new_region()
        
        elif choice.isdigit():
            idx = int(choice)
            if 1 <= idx <= len(selector.regions):
                region_names = list(selector.regions.keys())
                region_name = region_names[idx - 1]
                region_dict = selector.regions[region_name]
                
                print(f"\n选择区域: {region_name}")
                print("[1] 预览区域")
                print("[2] 编辑区域")
                print("[3] 使用此区域")
                print("[0] 返回")
                
                sub_choice = input("请选择: ")
                
                if sub_choice == '1':
                    selector.preview_region(region_name, region_dict)
                elif sub_choice == '2':
                    selector.edit_region(region_name)
                elif sub_choice == '3':
                    print(f"✅ 使用区域: {region_name}")
                    # 这里可以启动 region_assistant 使用这个区域
                    # 暂时只是打印信息
                    print(f"区域参数: {region_dict}")
                    
                    # 捕获并显示区域
                    img = selector.capture_region(region_dict)
                    if img is not None:
                        cv2.imshow(f"区域: {region_name}", img)
                        print("按任意键关闭预览...")
                        cv2.waitKey(0)
                        cv2.destroyAllWindows()
        
        input("\n按回车键继续...")

if __name__ == "__main__":
    main()