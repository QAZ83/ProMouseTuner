#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GPU VRAM Sync Server - خادم المزامنة
=====================================
خادم المزامنة للجهاز البعيد (RTX 5080)

الاستخدام:
    python sync_server.py --port 9090

المميزات:
- استقبال طلبات المزامنة من GPU الرئيسي
- توزيع الحمل الحسابي
- مراقبة الأداء والموارد
- دعم عدة عملاء في نفس الوقت
"""

import socket
import threading
import json
import time
import argparse
import signal
import sys
from datetime import datetime
from typing import Optional, Dict, Any, List

# محاولة استيراد مكتبات GPU
try:
    import pynvml
    NVIDIA_AVAILABLE = True
except ImportError:
    NVIDIA_AVAILABLE = False
    print("⚠️ تحذير: مكتبة pynvml غير متوفرة. بعض الميزات قد لا تعمل.")


class GPUInfo:
    """معلومات GPU"""
    def __init__(self):
        self.name = "Unknown"
        self.total_memory = 0
        self.used_memory = 0
        self.free_memory = 0
        self.temperature = 0
        self.utilization = 0
        self.power_usage = 0


class GPUMonitor:
    """مراقب GPU"""

    def __init__(self):
        self.gpus: List[GPUInfo] = []
        if NVIDIA_AVAILABLE:
            try:
                pynvml.nvmlInit()
                print("✅ تم تهيئة NVML بنجاح")
            except Exception as e:
                print(f"❌ فشل تهيئة NVML: {e}")

    def get_gpu_info(self) -> List[GPUInfo]:
        """الحصول على معلومات GPU"""
        gpus = []

        if not NVIDIA_AVAILABLE:
            # بيانات وهمية للاختبار
            gpu = GPUInfo()
            gpu.name = "NVIDIA RTX 5080 (Simulated)"
            gpu.total_memory = 16 * 1024  # 16 GB
            gpu.used_memory = 4 * 1024
            gpu.free_memory = 12 * 1024
            gpu.temperature = 60
            gpu.utilization = 30
            gpu.power_usage = 250
            gpus.append(gpu)
            return gpus

        try:
            device_count = pynvml.nvmlDeviceGetCount()
            for i in range(device_count):
                handle = pynvml.nvmlDeviceGetHandleByIndex(i)
                gpu = GPUInfo()

                gpu.name = pynvml.nvmlDeviceGetName(handle)
                if isinstance(gpu.name, bytes):
                    gpu.name = gpu.name.decode('utf-8')

                mem_info = pynvml.nvmlDeviceGetMemoryInfo(handle)
                gpu.total_memory = mem_info.total // (1024 * 1024)  # MB
                gpu.used_memory = mem_info.used // (1024 * 1024)
                gpu.free_memory = mem_info.free // (1024 * 1024)

                try:
                    gpu.temperature = pynvml.nvmlDeviceGetTemperature(
                        handle, pynvml.NVML_TEMPERATURE_GPU
                    )
                except:
                    gpu.temperature = 0

                try:
                    util = pynvml.nvmlDeviceGetUtilizationRates(handle)
                    gpu.utilization = util.gpu
                except:
                    gpu.utilization = 0

                try:
                    gpu.power_usage = pynvml.nvmlDeviceGetPowerUsage(handle) // 1000
                except:
                    gpu.power_usage = 0

                gpus.append(gpu)

        except Exception as e:
            print(f"❌ خطأ في قراءة معلومات GPU: {e}")

        return gpus

    def __del__(self):
        """تنظيف الموارد"""
        if NVIDIA_AVAILABLE:
            try:
                pynvml.nvmlShutdown()
            except:
                pass


class ClientHandler:
    """معالج العميل"""

    def __init__(self, client_socket: socket.socket, address: tuple, gpu_monitor: GPUMonitor):
        self.socket = client_socket
        self.address = address
        self.gpu_monitor = gpu_monitor
        self.running = True

    def handle(self):
        """معالجة طلبات العميل"""
        print(f"✅ عميل جديد متصل: {self.address[0]}:{self.address[1]}")

        try:
            while self.running:
                # استقبال البيانات
                data = self._receive_data()
                if not data:
                    break

                # معالجة الطلب
                response = self._process_request(data)

                # إرسال الرد
                if not self._send_data(response):
                    break

        except Exception as e:
            print(f"❌ خطأ في معالجة العميل {self.address}: {e}")

        finally:
            self.socket.close()
            print(f"🔌 تم قطع الاتصال: {self.address[0]}:{self.address[1]}")

    def _receive_data(self) -> Optional[Dict[str, Any]]:
        """استقبال بيانات من العميل"""
        try:
            # قراءة طول الرسالة
            length_bytes = self.socket.recv(4)
            if not length_bytes:
                return None

            length = int.from_bytes(length_bytes, 'big')

            # قراءة البيانات
            data = b''
            while len(data) < length:
                chunk = self.socket.recv(min(length - len(data), 4096))
                if not chunk:
                    return None
                data += chunk

            return json.loads(data.decode('utf-8'))

        except Exception as e:
            print(f"❌ خطأ في استقبال البيانات: {e}")
            return None

    def _send_data(self, data: Dict[str, Any]) -> bool:
        """إرسال بيانات للعميل"""
        try:
            message = json.dumps(data).encode('utf-8')
            self.socket.sendall(len(message).to_bytes(4, 'big'))
            self.socket.sendall(message)
            return True
        except Exception as e:
            print(f"❌ خطأ في إرسال البيانات: {e}")
            return False

    def _process_request(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """معالجة الطلب"""
        request_type = data.get('type', 'unknown')

        if request_type == 'sync':
            return self._handle_sync(data)
        elif request_type == 'info':
            return self._handle_info()
        else:
            return {'status': 'error', 'message': f'نوع طلب غير معروف: {request_type}'}

    def _handle_sync(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """معالجة طلب المزامنة"""
        iteration = data.get('iteration', 0)
        remote_gpus = data.get('gpus', [])

        # الحصول على معلومات GPU المحلية
        local_gpus = self.gpu_monitor.get_gpu_info()

        # طباعة معلومات المزامنة
        timestamp = datetime.now().strftime("%H:%M:%S")
        print(f"[{timestamp}] 🔄 مزامنة #{iteration} من {self.address[0]}")

        for i, gpu_data in enumerate(remote_gpus):
            print(f"  GPU البعيد {i}: {gpu_data.get('name', 'Unknown')} - "
                  f"الاستخدام: {gpu_data.get('used_memory', 0)} MB / "
                  f"{gpu_data.get('total_memory', 0)} MB "
                  f"({gpu_data.get('utilization', 0)}%)")

        # إعداد الرد
        response = {
            'status': 'success',
            'iteration': iteration,
            'timestamp': timestamp,
            'local_gpus': [{
                'name': gpu.name,
                'used_memory': gpu.used_memory,
                'total_memory': gpu.total_memory,
                'free_memory': gpu.free_memory,
                'utilization': gpu.utilization,
                'temperature': gpu.temperature,
                'power_usage': gpu.power_usage
            } for gpu in local_gpus]
        }

        return response

    def _handle_info(self) -> Dict[str, Any]:
        """معالجة طلب معلومات GPU"""
        gpus = self.gpu_monitor.get_gpu_info()

        return {
            'status': 'success',
            'gpus': [{
                'name': gpu.name,
                'total_memory': gpu.total_memory,
                'used_memory': gpu.used_memory,
                'free_memory': gpu.free_memory,
                'utilization': gpu.utilization,
                'temperature': gpu.temperature,
                'power_usage': gpu.power_usage
            } for gpu in gpus]
        }


class SyncServer:
    """خادم المزامنة"""

    def __init__(self, host: str = '0.0.0.0', port: int = 9090):
        self.host = host
        self.port = port
        self.server_socket: Optional[socket.socket] = None
        self.running = False
        self.gpu_monitor = GPUMonitor()
        self.clients: List[threading.Thread] = []

    def start(self):
        """بدء الخادم"""
        try:
            # إنشاء socket
            self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

            # ربط المنفذ
            self.server_socket.bind((self.host, self.port))

            # الاستماع للاتصالات
            self.server_socket.listen(5)

            self.running = True

            print("="*70)
            print("🚀 خادم المزامنة يعمل الآن!")
            print("="*70)
            print(f"📡 الاستماع على: {self.host}:{self.port}")
            print(f"🖥️  GPU المتاحة:")

            gpus = self.gpu_monitor.get_gpu_info()
            for i, gpu in enumerate(gpus):
                print(f"   GPU {i}: {gpu.name}")
                print(f"   الذاكرة: {gpu.used_memory}/{gpu.total_memory} MB")
                print(f"   الاستخدام: {gpu.utilization}%")
                print(f"   درجة الحرارة: {gpu.temperature}°C")

            print("="*70)
            print("⏳ في انتظار الاتصالات...")
            print("   اضغط Ctrl+C للإيقاف")
            print("="*70)

            # قبول الاتصالات
            while self.running:
                try:
                    client_socket, address = self.server_socket.accept()

                    # إنشاء معالج للعميل
                    handler = ClientHandler(client_socket, address, self.gpu_monitor)

                    # تشغيل المعالج في thread منفصل
                    client_thread = threading.Thread(
                        target=handler.handle,
                        daemon=True
                    )
                    client_thread.start()
                    self.clients.append(client_thread)

                except socket.timeout:
                    continue
                except OSError:
                    if self.running:
                        raise

        except KeyboardInterrupt:
            print("\n⏹️  تم إيقاف الخادم بواسطة المستخدم")
        except Exception as e:
            print(f"❌ خطأ في الخادم: {e}")
        finally:
            self.stop()

    def stop(self):
        """إيقاف الخادم"""
        print("\n🔌 جاري إيقاف الخادم...")
        self.running = False

        if self.server_socket:
            try:
                self.server_socket.close()
            except:
                pass

        print("✅ تم إيقاف الخادم بنجاح")


def signal_handler(signum, frame):
    """معالج إشارات النظام"""
    print("\n⏹️  تم استقبال إشارة الإيقاف...")
    sys.exit(0)


def main():
    """الدالة الرئيسية"""
    # معالجة الوسائط
    parser = argparse.ArgumentParser(
        description='🚀 خادم مزامنة GPU VRAM',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
أمثلة الاستخدام:
  python sync_server.py
  python sync_server.py --port 9090
  python sync_server.py --host 192.168.1.100 --port 8080

ملاحظات:
  - يجب تشغيل هذا الخادم على الجهاز البعيد (RTX 5080)
  - تأكد من فتح المنفذ على جدار الحماية
  - استخدم نفس المنفذ في البرنامج الرئيسي
        """
    )

    parser.add_argument(
        '--host',
        type=str,
        default='0.0.0.0',
        help='عنوان IP للاستماع عليه (افتراضي: 0.0.0.0)'
    )

    parser.add_argument(
        '--port',
        type=int,
        default=9090,
        help='المنفذ للاستماع عليه (افتراضي: 9090)'
    )

    parser.add_argument(
        '--verbose',
        action='store_true',
        help='تفعيل الوضع التفصيلي'
    )

    args = parser.parse_args()

    # تسجيل معالج الإشارات
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    # التحقق من المتطلبات
    print("🔍 التحقق من المتطلبات...")

    if not NVIDIA_AVAILABLE:
        print("⚠️ تحذير: مكتبة pynvml غير متوفرة")
        print("   تثبيت: pip install nvidia-ml-py3")
        print("   سيتم استخدام بيانات وهمية للاختبار")

    print("✅ جاهز للبدء!\n")

    # إنشاء وتشغيل الخادم
    server = SyncServer(host=args.host, port=args.port)
    server.start()


if __name__ == "__main__":
    main()
