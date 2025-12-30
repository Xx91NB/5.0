#!/usr/bin/env python3
"""
配置加载器 - 统一管理配置加载
"""
import os
import yaml
import json
import configparser
from pathlib import Path
from typing import Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)

class ConfigLoader:
    """配置加载器"""
    
    @staticmethod
    def load_config(config_path: str = "config/default.yaml") -> Dict:
        """
        加载配置
        
        Args:
            config_path: 配置文件路径
            
        Returns:
            配置字典
        """
        config = {}
        
        try:
            # 加载主配置
            main_config = ConfigLoader._load_yaml_config(config_path)
            if main_config:
                config.update(main_config)
            
            # 加载语音配置
            voice_config = ConfigLoader._load_ini_config("config/voice_config.ini")
            if voice_config:
                config['voice'] = voice_config
            
            # 加载商品识别配置
            product_config = ConfigLoader._load_ini_config("config/product_config.ini")
            if product_config:
                config['product'] = product_config
            
            # 加载校准配置
            calibration_config = ConfigLoader._load_yaml_config("config/calibration.yaml")
            if calibration_config:
                config['calibration'] = calibration_config
            
            logger.info(f"配置加载成功: {config_path}")
            
        except Exception as e:
            logger.error(f"加载配置失败: {e}")
        
        return config
    
    @staticmethod
    def _load_yaml_config(file_path: str) -> Optional[Dict]:
        """加载YAML配置"""
        try:
            path = Path(file_path)
            if not path.exists():
                logger.warning(f"YAML配置文件不存在: {file_path}")
                return None
            
            with open(path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
            
            return config
            
        except Exception as e:
            logger.error(f"加载YAML配置失败 {file_path}: {e}")
            return None
    
    @staticmethod
    def _load_ini_config(file_path: str) -> Optional[Dict]:
        """加载INI配置"""
        try:
            path = Path(file_path)
            if not path.exists():
                logger.warning(f"INI配置文件不存在: {file_path}")
                return None
            
            config = {}
            parser = configparser.ConfigParser()
            parser.read(path, encoding='utf-8')
            
            for section in parser.sections():
                config[section] = {}
                for key, value in parser.items(section):
                    config[section][key] = ConfigLoader._parse_value(value)
            
            return config
            
        except Exception as e:
            logger.error(f"加载INI配置失败 {file_path}: {e}")
            return None
    
    @staticmethod
    def _parse_value(value: str) -> Any:
        """解析配置值"""
        # 尝试转换为数字
        try:
            if '.' in value:
                return float(value)
            else:
                return int(value)
        except ValueError:
            pass
        
        # 尝试转换为布尔值
        if value.lower() in ('true', 'yes', 'on', '1'):
            return True
        if value.lower() in ('false', 'no', 'off', '0'):
            return False
        
        # 保持字符串
        return value
    
    @staticmethod
    def save_config(config: Dict, config_path: str = "config/default.yaml"):
        """
        保存配置
        
        Args:
            config: 配置字典
            config_path: 配置文件路径
        """
        try:
            path = Path(config_path)
            path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(path, 'w', encoding='utf-8') as f:
                yaml.dump(config, f, default_flow_style=False, allow_unicode=True)
            
            logger.info(f"配置已保存到: {config_path}")
            
        except Exception as e:
            logger.error(f"保存配置失败: {e}")
    
    @staticmethod
    def create_default_config():
        """创建默认配置"""
        default_config = {
            'system': {
                'name': '直播智能助手系统',
                'version': '5.0',
                'default_mode': 'both',
                'debug_mode': False,
                'auto_save': True
            },
            'voice_recognition': {
                'model_path': 'data/voice_models/vosk-model-small-cn-0.22',
                'sample_rate': 16000,
                'keywords': ['添加商品', '识别商品', '拍照', '停止', '帮助']
            },
            'product_recognition': {
                'camera_id': 0,
                'min_matches': 10,
                'match_ratio': 0.75
            }
        }
        
        ConfigLoader.save_config(default_config)
        
        # 创建语音配置
        voice_config = {
            'voice_settings': {
                'model_path': 'data/voice_models/vosk-model-small-cn-0.22',
                'sample_rate': '16000',
                'sensitivity': '0.8',
                'command_cooldown': '2.0'
            }
        }
        ConfigLoader._save_ini_config(voice_config, "config/voice_config.ini")
        
        # 创建商品识别配置
        product_config = {
            'detector_settings': {
                'nfeatures': '1000',
                'min_matches': '10',
                'match_ratio': '0.75'
            }
        }
        ConfigLoader._save_ini_config(product_config, "config/product_config.ini")
    
    @staticmethod
    def _save_ini_config(config: Dict, file_path: str):
        """保存INI配置"""
        try:
            parser = configparser.ConfigParser()
            
            for section, options in config.items():
                parser[section] = options
            
            path = Path(file_path)
            path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(path, 'w', encoding='utf-8') as f:
                parser.write(f)
            
            logger.info(f"INI配置已保存到: {file_path}")
            
        except Exception as e:
            logger.error(f"保存INI配置失败: {e}")