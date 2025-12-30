#!/usr/bin/env python3
"""
输出管理器 - 负责系统所有输出，包括txt文件生成
"""
import os
import json
import csv
import time
import logging
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Any

logger = logging.getLogger(__name__)

class OutputManager:
    """输出管理器"""
    
    def __init__(self, config: Optional[Dict] = None):
        """
        初始化输出管理器
        
        Args:
            config: 配置字典
        """
        self.config = config or {}
        
        # 输出目录
        self.output_dir = Path(self.config.get('paths', {}).get('outputs', 'outputs'))
        self.ensure_directories()
        
        # 商品检测记录文件
        self.products_file = self.output_dir / "products.txt"
        self.products_csv = self.output_dir / "products.csv"
        
        # 初始化CSV文件头
        self._init_csv_file()
        
        logger.info("输出管理器初始化完成")
    
    def ensure_directories(self):
        """确保所有输出目录存在"""
        directories = [
            self.output_dir,
            self.output_dir / "screenshots",
            self.output_dir / "matches",
            self.output_dir / "recordings",
            self.output_dir / "reports",
            self.output_dir / "products"
        ]
        
        for directory in directories:
            directory.mkdir(parents=True, exist_ok=True)
    
    def _init_csv_file(self):
        """初始化CSV文件"""
        if not self.products_csv.exists():
            with open(self.products_csv, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow([
                    'timestamp', 'product_id', 'product_name', 
                    'confidence', 'match_count', 'processing_time',
                    'mode', 'source', 'frame_count'
                ])
    
    def save_product_detection(self, product_info: Dict) -> Path:
        """
        保存商品检测结果到txt文件
        
        Args:
            product_info: 商品信息字典
            
        Returns:
            保存的文件路径
        """
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            # 生成唯一文件名
            product_name = product_info.get('name', 'unknown').replace(' ', '_')
            filename = f"product_{product_name}_{timestamp}.txt"
            filepath = self.output_dir / "products" / filename
            
            # 写入详细信息
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write("=" * 50 + "\n")
                f.write("商品检测结果\n")
                f.write("=" * 50 + "\n\n")
                
                f.write(f"商品ID: {product_info.get('name', '未知')}\n")
                f.write(f"商品名称: {self._get_product_display_name(product_info.get('name'))}\n")
                f.write(f"检测时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"置信度: {product_info.get('confidence', 0):.4f}\n")
                f.write(f"匹配特征点: {product_info.get('match_count', 0)}\n")
                f.write(f"处理时间: {product_info.get('processing_time', 0):.3f}秒\n")
                
                if 'avg_distance' in product_info:
                    f.write(f"平均匹配距离: {product_info.get('avg_distance', 0):.2f}\n")
                
                if 'features_count' in product_info:
                    f.write(f"模板特征点数: {product_info.get('features_count', 0)}\n")
                
                f.write(f"模板文件: {product_info.get('file', 'N/A')}\n")
                f.write("\n" + "=" * 50 + "\n")
            
            # 追加到统一的产品记录文件
            self._append_to_products_file(product_info)
            
            # 保存到CSV
            self._save_to_csv(product_info)
            
            logger.info(f"商品检测结果已保存到: {filepath}")
            return filepath
            
        except Exception as e:
            logger.error(f"保存商品检测结果失败: {e}")
            return None
    
    def _get_product_display_name(self, product_id: str) -> str:
        """获取商品显示名称"""
        # 这里可以添加商品ID到名称的映射
        # 例如从数据库或配置文件中读取
        name_mapping = {
            'shouji': '智能手机',
            'shuibei': '保温水杯',
            'shuben': '书籍',
            '手机': '智能手机',
            '水杯': '保温水杯',
            '书本': '书籍'
        }
        
        return name_mapping.get(product_id, product_id)
    
    def _append_to_products_file(self, product_info: Dict):
        """追加到统一的产品记录文件"""
        try:
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            product_name = product_info.get('name', 'unknown')
            confidence = product_info.get('confidence', 0)
            
            line = f"[{timestamp}] 商品: {product_name} | 置信度: {confidence:.3f} "
            line += f"| 匹配: {product_info.get('match_count', 0)}点\n"
            
            with open(self.products_file, 'a', encoding='utf-8') as f:
                f.write(line)
                
        except Exception as e:
            logger.error(f"追加到产品记录文件失败: {e}")
    
    def _save_to_csv(self, product_info: Dict):
        """保存到CSV文件"""
        try:
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
            
            with open(self.products_csv, 'a', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow([
                    timestamp,
                    product_info.get('name', ''),
                    self._get_product_display_name(product_info.get('name')),
                    f"{product_info.get('confidence', 0):.4f}",
                    product_info.get('match_count', 0),
                    f"{product_info.get('processing_time', 0):.3f}",
                    product_info.get('mode', 'product'),
                    product_info.get('source', 'camera'),
                    product_info.get('frame_count', 0)
                ])
                
        except Exception as e:
            logger.error(f"保存到CSV失败: {e}")
    
    def save_voice_command(self, command_info: Dict) -> Path:
        """
        保存语音命令记录
        
        Args:
            command_info: 命令信息字典
            
        Returns:
            保存的文件路径
        """
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"voice_command_{timestamp}.txt"
            filepath = self.output_dir / "voice_commands" / filename
            
            # 确保目录存在
            filepath.parent.mkdir(parents=True, exist_ok=True)
            
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write("=" * 50 + "\n")
                f.write("语音命令记录\n")
                f.write("=" * 50 + "\n\n")
                
                f.write(f"命令文本: {command_info.get('text', '')}\n")
                f.write(f"命令类型: {command_info.get('type', 'unknown')}\n")
                f.write(f"置信度: {command_info.get('confidence', 0):.3f}\n")
                f.write(f"时间戳: {datetime.fromtimestamp(command_info.get('timestamp', time.time()))}\n")
                f.write(f"原始结果: {json.dumps(command_info.get('raw_result', {}), ensure_ascii=False, indent=2)}\n")
                f.write("\n" + "=" * 50 + "\n")
            
            logger.info(f"语音命令已保存到: {filepath}")
            return filepath
            
        except Exception as e:
            logger.error(f"保存语音命令失败: {e}")
            return None
    
    def save_screenshot(self, image_data, filename: Optional[str] = None) -> Path:
        """
        保存截图
        
        Args:
            image_data: 图像数据
            filename: 文件名（可选）
            
        Returns:
            保存的文件路径
        """
        try:
            import cv2
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            if not filename:
                filename = f"screenshot_{timestamp}.jpg"
            
            filepath = self.output_dir / "screenshots" / filename
            
            cv2.imwrite(str(filepath), image_data)
            logger.info(f"截图已保存到: {filepath}")
            return filepath
            
        except Exception as e:
            logger.error(f"保存截图失败: {e}")
            return None
    
    def save_detection_result(self, image_data, detection_result: Dict, filename: Optional[str] = None) -> Path:
        """
        保存检测结果（图像+数据）
        
        Args:
            image_data: 图像数据
            detection_result: 检测结果
            filename: 文件名（可选）
            
        Returns:
            保存的文件路径
        """
        try:
            import cv2
            import json
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            if not filename:
                product_name = detection_result.get('matches', [{}])[0].get('name', 'unknown')
                filename = f"detection_{product_name}_{timestamp}"
            
            # 保存图像
            image_path = self.output_dir / "matches" / f"{filename}.jpg"
            cv2.imwrite(str(image_path), image_data)
            
            # 保存JSON数据
            json_path = self.output_dir / "matches" / f"{filename}.json"
            with open(json_path, 'w', encoding='utf-8') as f:
                json.dump(detection_result, f, ensure_ascii=False, indent=2)
            
            logger.info(f"检测结果已保存: {image_path}, {json_path}")
            return image_path
            
        except Exception as e:
            logger.error(f"保存检测结果失败: {e}")
            return None
    
    def generate_report(self, report_data: Dict, report_type: str = "daily") -> Path:
        """
        生成报告
        
        Args:
            report_data: 报告数据
            report_type: 报告类型
            
        Returns:
            报告文件路径
        """
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"report_{report_type}_{timestamp}.txt"
            filepath = self.output_dir / "reports" / filename
            
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write("=" * 60 + "\n")
                f.write(f"直播助手系统报告 - {report_type}\n")
                f.write(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write("=" * 60 + "\n\n")
                
                # 系统状态
                if 'system' in report_data:
                    f.write("系统状态:\n")
                    f.write(f"  运行模式: {report_data['system'].get('mode', 'N/A')}\n")
                    f.write(f"  运行时长: {report_data['system'].get('uptime', 'N/A')}\n")
                    f.write(f"  启动时间: {report_data['system'].get('start_time', 'N/A')}\n\n")
                
                # 商品检测统计
                if 'products' in report_data:
                    f.write("商品检测统计:\n")
                    f.write(f"  检测次数: {report_data['products'].get('detection_count', 0)}\n")
                    f.write(f"  识别商品数: {report_data['products'].get('unique_products', 0)}\n")
                    f.write(f"  平均置信度: {report_data['products'].get('avg_confidence', 0):.3f}\n")
                    
                    # 商品列表
                    if 'product_list' in report_data['products']:
                        f.write("\n  商品列表:\n")
                        for product in report_data['products']['product_list']:
                            f.write(f"    - {product['name']}: {product['count']}次 "
                                  f"(平均置信度: {product.get('avg_confidence', 0):.3f})\n")
                    f.write("\n")
                
                # 语音命令统计
                if 'voice' in report_data:
                    f.write("语音命令统计:\n")
                    f.write(f"  命令总数: {report_data['voice'].get('command_count', 0)}\n")
                    f.write(f"  识别成功率: {report_data['voice'].get('success_rate', 0):.1f}%\n")
                    
                    # 常用命令
                    if 'top_commands' in report_data['voice']:
                        f.write("\n  常用命令:\n")
                        for cmd in report_data['voice']['top_commands']:
                            f.write(f"    - {cmd['command']}: {cmd['count']}次\n")
                    f.write("\n")
                
                # 性能统计
                if 'performance' in report_data:
                    f.write("性能统计:\n")
                    f.write(f"  处理总帧数: {report_data['performance'].get('frames_processed', 0)}\n")
                    f.write(f"  平均FPS: {report_data['performance'].get('avg_fps', 0):.1f}\n")
                    f.write(f"  平均处理时间: {report_data['performance'].get('avg_processing_time', 0):.3f}秒\n")
                    f.write(f"  内存使用: {report_data['performance'].get('memory_usage', 'N/A')}\n")
                    f.write(f"  CPU使用率: {report_data['performance'].get('cpu_usage', 'N/A')}\n\n")
                
                f.write("=" * 60 + "\n")
                f.write("报告结束\n")
                f.write("=" * 60 + "\n")
            
            logger.info(f"报告已生成: {filepath}")
            return filepath
            
        except Exception as e:
            logger.error(f"生成报告失败: {e}")
            return None
    
    def log_event(self, event_type: str, event_data: Dict):
        """
        记录事件
        
        Args:
            event_type: 事件类型
            event_data: 事件数据
        """
        try:
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            log_file = self.output_dir / "system_events.log"
            
            log_entry = f"[{timestamp}] [{event_type}] {json.dumps(event_data, ensure_ascii=False)}\n"
            
            with open(log_file, 'a', encoding='utf-8') as f:
                f.write(log_entry)
                
        except Exception as e:
            logger.error(f"记录事件失败: {e}")
    
    def get_product_statistics(self) -> Dict:
        """获取商品统计信息"""
        try:
            if not self.products_csv.exists():
                return {}
            
            products = {}
            with open(self.products_csv, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    product_id = row['product_id']
                    if product_id not in products:
                        products[product_id] = {
                            'name': row['product_name'],
                            'count': 0,
                            'confidences': [],
                            'last_detected': row['timestamp']
                        }
                    
                    products[product_id]['count'] += 1
                    products[product_id]['confidences'].append(float(row['confidence']))
            
            # 计算平均值
            for product_id, data in products.items():
                if data['confidences']:
                    data['avg_confidence'] = sum(data['confidences']) / len(data['confidences'])
                else:
                    data['avg_confidence'] = 0
            
            return products
            
        except Exception as e:
            logger.error(f"获取商品统计失败: {e}")
            return {}