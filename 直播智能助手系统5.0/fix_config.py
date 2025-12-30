import os
import yaml
import shutil

def fix_configs():
    """修复配置文件"""
    config_dir = "config"
    
    # 1. 如果不存在 config.yaml，从 default.yaml 复制
    default_config = os.path.join(config_dir, "default.yaml")
    main_config = os.path.join(config_dir, "config.yaml")
    
    if not os.path.exists(main_config) and os.path.exists(default_config):
        shutil.copy2(default_config, main_config)
        print("✅ 已创建 config.yaml (从 default.yaml 复制)")
    
    # 2. 确保配置正确
    if os.path.exists(main_config):
        with open(main_config, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
        
        # 确保关键配置存在
        if 'product_recognition' not in config:
            config['product_recognition'] = {}
        
        config['product_recognition']['templates_dir'] = "data/images_material"
        
        # 添加视频配置
        if 'video' not in config:
            config['video'] = {}
        config['video']['videos_dir'] = "data/videos"
        
        # 保存
        with open(main_config, 'w', encoding='utf-8') as f:
            yaml.dump(config, f, allow_unicode=True, default_flow_style=False)
        
        print("✅ 已更新 config.yaml 配置")
    
    # 3. 创建视频目录
    os.makedirs("data/videos", exist_ok=True)
    print("✅ 已创建视频目录: data/videos")
    
    # 4. 创建增强版配置的备份
    enhanced_config = os.path.join(config_dir, "enhanced_config.yaml")
    if not os.path.exists(enhanced_config):
        # 创建基本增强配置
        enhanced_config_data = {
            'enhanced': {
                'prelearn': True,
                'multimodal': True,
                'fusion_strategy': 'weighted',
                'templates_dir': 'data/images_material',
                'videos_dir': 'data/videos'
            }
        }
        
        with open(enhanced_config, 'w', encoding='utf-8') as f:
            yaml.dump(enhanced_config_data, f, allow_unicode=True, default_flow_style=False)
        
        print("✅ 已创建增强版配置: enhanced_config.yaml")

if __name__ == "__main__":
    fix_configs()