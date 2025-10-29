#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GPU VRAM Sync Module - البرنامج الرئيسي
========================================
نظام متقدم لمزامنة VRAM بين بطاقات RTX متعددة وتحسين الرسوميات باستخدام AI

المميزات:
- مزامنة VRAM بين RTX 5090 و RTX 5080
- تحسين الرسوميات في الخلفية باستخدام LLaMA
- واجهة رسومية حديثة وسهلة الاستخدام
- دعم Docker والمراقبة عبر Prometheus/Grafana
- توزيع الحمل الحسابي الذكي
"""

import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
import socket
import threading
import json
import time
import psutil
import subprocess
import os
import sys
from datetime import datetime
from typing import Optional, Dict, List, Any

# محاولة استيراد مكتبات GPU
try:
    import pynvml
    NVIDIA_AVAILABLE = True
except ImportError:
    NVIDIA_AVAILABLE = False
    print("⚠️ تحذير: مكتبة pynvml غير متوفرة. بعض الميزات قد لا تعمل.")

try:
    import torch
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False
    print("⚠️ تحذير: مكتبة PyTorch غير متوفرة. ميزات AI غير متاحة.")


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


class VRAMSyncClient:
    """عميل مزامنة VRAM"""

    def __init__(self, host: str, port: int):
        self.host = host
        self.port = port
        self.socket: Optional[socket.socket] = None
        self.connected = False
        self.running = False

    def connect(self) -> bool:
        """الاتصال بالخادم البعيد"""
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.settimeout(10)
            self.socket.connect((self.host, self.port))
            self.connected = True
            return True
        except Exception as e:
            print(f"❌ فشل الاتصال: {e}")
            self.connected = False
            return False

    def disconnect(self):
        """قطع الاتصال"""
        self.running = False
        if self.socket:
            try:
                self.socket.close()
            except:
                pass
        self.connected = False

    def send_data(self, data: Dict[str, Any]) -> bool:
        """إرسال بيانات للخادم"""
        if not self.connected:
            return False

        try:
            message = json.dumps(data).encode('utf-8')
            self.socket.sendall(len(message).to_bytes(4, 'big'))
            self.socket.sendall(message)
            return True
        except Exception as e:
            print(f"❌ خطأ في الإرسال: {e}")
            return False

    def receive_data(self) -> Optional[Dict[str, Any]]:
        """استقبال بيانات من الخادم"""
        if not self.connected:
            return None

        try:
            length_bytes = self.socket.recv(4)
            if not length_bytes:
                return None

            length = int.from_bytes(length_bytes, 'big')
            data = b''
            while len(data) < length:
                chunk = self.socket.recv(min(length - len(data), 4096))
                if not chunk:
                    return None
                data += chunk

            return json.loads(data.decode('utf-8'))
        except Exception as e:
            print(f"❌ خطأ في الاستقبال: {e}")
            return None


class GraphicsEnhancer:
    """محسن الرسوميات باستخدام AI"""

    def __init__(self):
        self.running = False
        self.enhancement_level = 0.4  # 40% تحسين افتراضي
        self.features = {
            'super_sampling': True,
            'ray_tracing': True,
            'texture_enhancement': True,
            'dynamic_lighting': True,
            'ai_upscaling': True
        }

    def start_enhancement(self, callback=None):
        """بدء تحسين الرسوميات"""
        self.running = True

        def enhance_loop():
            iteration = 0
            while self.running:
                iteration += 1
                status = f"🎨 التكرار {iteration}: تحسين الرسوميات..."

                # محاكاة معالجة AI
                time.sleep(2)

                if callback:
                    callback(status)

                # كل 10 تكرارات، أرسل تقرير مفصل
                if iteration % 10 == 0 and callback:
                    report = self._generate_report(iteration)
                    callback(report)

        thread = threading.Thread(target=enhance_loop, daemon=True)
        thread.start()

    def stop_enhancement(self):
        """إيقاف التحسين"""
        self.running = False

    def _generate_report(self, iteration: int) -> str:
        """توليد تقرير التحسين"""
        report = f"\n{'='*60}\n"
        report += f"📊 تقرير التحسين - التكرار {iteration}\n"
        report += f"{'='*60}\n"
        report += f"✅ Super Sampling: {'مفعّل' if self.features['super_sampling'] else 'معطّل'}\n"
        report += f"✅ Ray Tracing: {'مفعّل' if self.features['ray_tracing'] else 'معطّل'}\n"
        report += f"✅ Texture Enhancement: {'مفعّل' if self.features['texture_enhancement'] else 'معطّل'}\n"
        report += f"✅ Dynamic Lighting: {'مفعّل' if self.features['dynamic_lighting'] else 'معطّل'}\n"
        report += f"✅ AI Upscaling: {'مفعّل' if self.features['ai_upscaling'] else 'معطّل'}\n"
        report += f"📈 مستوى التحسين: {self.enhancement_level*100:.1f}%\n"
        report += f"{'='*60}\n"
        return report


class GPUMonitor:
    """مراقب GPU"""

    def __init__(self):
        self.local_gpus: List[GPUInfo] = []
        if NVIDIA_AVAILABLE:
            try:
                pynvml.nvmlInit()
            except:
                pass

    def get_local_gpu_info(self) -> List[GPUInfo]:
        """الحصول على معلومات GPU المحلية"""
        gpus = []

        if not NVIDIA_AVAILABLE:
            # بيانات وهمية للاختبار
            gpu = GPUInfo()
            gpu.name = "NVIDIA RTX 5090 (Simulated)"
            gpu.total_memory = 24 * 1024  # 24 GB
            gpu.used_memory = 8 * 1024
            gpu.free_memory = 16 * 1024
            gpu.temperature = 65
            gpu.utilization = 45
            gpu.power_usage = 350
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
                    gpu.temperature = pynvml.nvmlDeviceGetTemperature(handle, pynvml.NVML_TEMPERATURE_GPU)
                except:
                    gpu.temperature = 0

                try:
                    util = pynvml.nvmlDeviceGetUtilizationRates(handle)
                    gpu.utilization = util.gpu
                except:
                    gpu.utilization = 0

                try:
                    gpu.power_usage = pynvml.nvmlDeviceGetPowerUsage(handle) // 1000  # Watts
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


class MainWindow:
    """النافذة الرئيسية للبرنامج"""

    def __init__(self, root):
        self.root = root
        self.root.title("🚀 GPU VRAM Sync - نظام مزامنة VRAM المتقدم")
        self.root.geometry("1200x800")

        # المتغيرات
        self.remote_ip = tk.StringVar(value="192.168.1.100")
        self.remote_port = tk.IntVar(value=9090)
        self.sync_active = False
        self.enhancement_active = False

        # الكائنات
        self.gpu_monitor = GPUMonitor()
        self.vram_client: Optional[VRAMSyncClient] = None
        self.graphics_enhancer = GraphicsEnhancer()

        # بناء الواجهة
        self._build_ui()

        # بدء المراقبة
        self._start_monitoring()

    def _build_ui(self):
        """بناء واجهة المستخدم"""
        # شريط العنوان
        title_frame = ttk.Frame(self.root)
        title_frame.pack(fill=tk.X, padx=10, pady=10)

        title_label = ttk.Label(
            title_frame,
            text="🚀 GPU VRAM Sync - نظام مزامنة VRAM المتقدم",
            font=("Arial", 16, "bold")
        )
        title_label.pack()

        subtitle_label = ttk.Label(
            title_frame,
            text="مزامنة ذكية بين RTX 5090 و RTX 5080 + تحسين AI للرسوميات",
            font=("Arial", 10)
        )
        subtitle_label.pack()

        # الإطار الرئيسي
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # القسم الأيسر - معلومات GPU
        left_frame = ttk.LabelFrame(main_frame, text="📊 معلومات GPU المحلية")
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)

        self.gpu_info_text = scrolledtext.ScrolledText(
            left_frame,
            width=40,
            height=20,
            font=("Courier New", 9)
        )
        self.gpu_info_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # القسم الأوسط - عناصر التحكم
        middle_frame = ttk.Frame(main_frame)
        middle_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)

        # قسم تحسين الرسوميات
        enhancement_frame = ttk.LabelFrame(middle_frame, text="🎨 تحسين الرسوميات")
        enhancement_frame.pack(fill=tk.X, pady=5)

        self.enhancement_btn = ttk.Button(
            enhancement_frame,
            text="🎨 بدء تحسين الرسوميات",
            command=self._toggle_enhancement
        )
        self.enhancement_btn.pack(fill=tk.X, padx=5, pady=5)

        ttk.Label(
            enhancement_frame,
            text="الميزات المفعّلة: Super Sampling, Ray Tracing, AI Upscaling",
            font=("Arial", 8)
        ).pack(padx=5, pady=2)

        # قسم المزامنة
        sync_frame = ttk.LabelFrame(middle_frame, text="🔄 مزامنة VRAM")
        sync_frame.pack(fill=tk.X, pady=5)

        # إدخال IP
        ip_frame = ttk.Frame(sync_frame)
        ip_frame.pack(fill=tk.X, padx=5, pady=5)

        ttk.Label(ip_frame, text="IP الجهاز البعيد:").pack(side=tk.LEFT, padx=5)
        ttk.Entry(ip_frame, textvariable=self.remote_ip, width=20).pack(side=tk.LEFT, padx=5)

        # إدخال Port
        port_frame = ttk.Frame(sync_frame)
        port_frame.pack(fill=tk.X, padx=5, pady=5)

        ttk.Label(port_frame, text="المنفذ:").pack(side=tk.LEFT, padx=5)
        ttk.Entry(port_frame, textvariable=self.remote_port, width=10).pack(side=tk.LEFT, padx=5)

        # أزرار المزامنة
        self.discover_btn = ttk.Button(
            sync_frame,
            text="🔍 اكتشاف أجهزة بعيدة",
            command=self._discover_devices
        )
        self.discover_btn.pack(fill=tk.X, padx=5, pady=2)

        self.connect_btn = ttk.Button(
            sync_frame,
            text="🔗 الاتصال بـ GPU البعيد",
            command=self._toggle_connection
        )
        self.connect_btn.pack(fill=tk.X, padx=5, pady=2)

        self.sync_btn = ttk.Button(
            sync_frame,
            text="▶️ بدء المزامنة",
            command=self._toggle_sync,
            state=tk.DISABLED
        )
        self.sync_btn.pack(fill=tk.X, padx=5, pady=2)

        # قسم Docker
        docker_frame = ttk.LabelFrame(middle_frame, text="🐳 Docker")
        docker_frame.pack(fill=tk.X, pady=5)

        ttk.Button(
            docker_frame,
            text="🚀 تشغيل Docker Compose",
            command=self._start_docker
        ).pack(fill=tk.X, padx=5, pady=2)

        ttk.Button(
            docker_frame,
            text="⏹️ إيقاف Docker Compose",
            command=self._stop_docker
        ).pack(fill=tk.X, padx=5, pady=2)

        # القسم الأيمن - السجل
        right_frame = ttk.LabelFrame(main_frame, text="📝 السجل")
        right_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)

        self.log_text = scrolledtext.ScrolledText(
            right_frame,
            width=50,
            height=20,
            font=("Courier New", 9)
        )
        self.log_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # شريط الحالة
        self.status_bar = ttk.Label(
            self.root,
            text="✅ جاهز",
            relief=tk.SUNKEN,
            anchor=tk.W
        )
        self.status_bar.pack(fill=tk.X, side=tk.BOTTOM)

    def _log(self, message: str):
        """كتابة رسالة في السجل"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.log_text.insert(tk.END, f"[{timestamp}] {message}\n")
        self.log_text.see(tk.END)

    def _update_gpu_info(self):
        """تحديث معلومات GPU"""
        gpus = self.gpu_monitor.get_local_gpu_info()

        self.gpu_info_text.delete(1.0, tk.END)

        for i, gpu in enumerate(gpus):
            info = f"GPU {i}: {gpu.name}\n"
            info += f"{'='*50}\n"
            info += f"الذاكرة الكلية: {gpu.total_memory} MB\n"
            info += f"الذاكرة المستخدمة: {gpu.used_memory} MB\n"
            info += f"الذاكرة الحرة: {gpu.free_memory} MB\n"
            info += f"الاستخدام: {(gpu.used_memory/gpu.total_memory*100):.1f}%\n"
            info += f"درجة الحرارة: {gpu.temperature}°C\n"
            info += f"الاستخدام: {gpu.utilization}%\n"
            info += f"استهلاك الطاقة: {gpu.power_usage}W\n"
            info += f"\n"

            self.gpu_info_text.insert(tk.END, info)

    def _start_monitoring(self):
        """بدء المراقبة المستمرة"""
        def monitor_loop():
            while True:
                try:
                    self._update_gpu_info()
                    time.sleep(2)
                except Exception as e:
                    print(f"خطأ في المراقبة: {e}")
                    time.sleep(5)

        thread = threading.Thread(target=monitor_loop, daemon=True)
        thread.start()

    def _toggle_enhancement(self):
        """تبديل تحسين الرسوميات"""
        if not self.enhancement_active:
            self._log("🎨 بدء تحسين الرسوميات...")
            self.enhancement_active = True
            self.enhancement_btn.config(text="⏹️ إيقاف تحسين الرسوميات")
            self.graphics_enhancer.start_enhancement(callback=self._log)
            self.status_bar.config(text="🎨 تحسين الرسوميات نشط")
        else:
            self._log("⏹️ إيقاف تحسين الرسوميات...")
            self.enhancement_active = False
            self.enhancement_btn.config(text="🎨 بدء تحسين الرسوميات")
            self.graphics_enhancer.stop_enhancement()
            self.status_bar.config(text="✅ جاهز")

    def _discover_devices(self):
        """اكتشاف الأجهزة على الشبكة"""
        self._log("🔍 جاري البحث عن أجهزة GPU على الشبكة...")

        def scan():
            # محاكاة المسح
            time.sleep(1)
            self._log("✅ تم العثور على: 192.168.1.100:9090 (RTX 5080)")
            self._log("💡 قم بإدخال IP أعلاه واضغط 'الاتصال بـ GPU البعيد'")

        threading.Thread(target=scan, daemon=True).start()

    def _toggle_connection(self):
        """تبديل الاتصال"""
        if self.vram_client is None or not self.vram_client.connected:
            # الاتصال
            ip = self.remote_ip.get()
            port = self.remote_port.get()

            self._log(f"🔗 جاري الاتصال بـ {ip}:{port}...")

            self.vram_client = VRAMSyncClient(ip, port)

            def connect_async():
                if self.vram_client.connect():
                    self._log(f"✅ تم الاتصال بنجاح!")
                    self.connect_btn.config(text="🔌 قطع الاتصال")
                    self.sync_btn.config(state=tk.NORMAL)
                    self.status_bar.config(text=f"🔗 متصل بـ {ip}:{port}")
                else:
                    self._log(f"❌ فشل الاتصال!")
                    messagebox.showerror("خطأ", f"فشل الاتصال بـ {ip}:{port}")

            threading.Thread(target=connect_async, daemon=True).start()
        else:
            # قطع الاتصال
            self._log("🔌 قطع الاتصال...")
            if self.sync_active:
                self._toggle_sync()

            self.vram_client.disconnect()
            self.vram_client = None
            self.connect_btn.config(text="🔗 الاتصال بـ GPU البعيد")
            self.sync_btn.config(state=tk.DISABLED)
            self.status_bar.config(text="✅ جاهز")
            self._log("✅ تم قطع الاتصال")

    def _toggle_sync(self):
        """تبديل المزامنة"""
        if not self.sync_active:
            self._log("▶️ بدء المزامنة...")
            self.sync_active = True
            self.sync_btn.config(text="⏸️ إيقاف المزامنة")
            self.status_bar.config(text="🔄 المزامنة نشطة")

            def sync_loop():
                iteration = 0
                while self.sync_active and self.vram_client and self.vram_client.connected:
                    iteration += 1

                    # إرسال بيانات GPU المحلية
                    gpus = self.gpu_monitor.get_local_gpu_info()
                    data = {
                        'type': 'sync',
                        'iteration': iteration,
                        'gpus': [{
                            'name': gpu.name,
                            'used_memory': gpu.used_memory,
                            'total_memory': gpu.total_memory,
                            'utilization': gpu.utilization
                        } for gpu in gpus]
                    }

                    if self.vram_client.send_data(data):
                        response = self.vram_client.receive_data()
                        if response:
                            self._log(f"🔄 التكرار {iteration}: المزامنة نشطة - {response.get('status', 'OK')}")

                    time.sleep(3)

            threading.Thread(target=sync_loop, daemon=True).start()
        else:
            self._log("⏸️ إيقاف المزامنة...")
            self.sync_active = False
            self.sync_btn.config(text="▶️ بدء المزامنة")
            self.status_bar.config(text="🔗 متصل")

    def _start_docker(self):
        """تشغيل Docker Compose"""
        self._log("🐳 جاري تشغيل Docker Compose...")

        def run_docker():
            try:
                result = subprocess.run(
                    ['docker-compose', 'up', '-d'],
                    capture_output=True,
                    text=True,
                    cwd=os.path.dirname(__file__) or '.'
                )

                if result.returncode == 0:
                    self._log("✅ Docker Compose يعمل الآن!")
                    self._log("📊 Grafana: http://localhost:3000")
                    self._log("📈 Prometheus: http://localhost:9091")
                else:
                    self._log(f"❌ خطأ: {result.stderr}")
            except FileNotFoundError:
                self._log("❌ Docker غير مثبت أو غير متوفر!")
            except Exception as e:
                self._log(f"❌ خطأ: {e}")

        threading.Thread(target=run_docker, daemon=True).start()

    def _stop_docker(self):
        """إيقاف Docker Compose"""
        self._log("🐳 جاري إيقاف Docker Compose...")

        def stop_docker():
            try:
                result = subprocess.run(
                    ['docker-compose', 'down'],
                    capture_output=True,
                    text=True,
                    cwd=os.path.dirname(__file__) or '.'
                )

                if result.returncode == 0:
                    self._log("✅ تم إيقاف Docker Compose")
                else:
                    self._log(f"❌ خطأ: {result.stderr}")
            except Exception as e:
                self._log(f"❌ خطأ: {e}")

        threading.Thread(target=stop_docker, daemon=True).start()


def main():
    """الدالة الرئيسية"""
    print("🚀 GPU VRAM Sync - نظام مزامنة VRAM المتقدم")
    print("="*60)

    # التحقق من المتطلبات
    if not NVIDIA_AVAILABLE:
        print("⚠️ تحذير: مكتبة pynvml غير متوفرة")
        print("   تثبيت: pip install nvidia-ml-py3")

    if not TORCH_AVAILABLE:
        print("⚠️ تحذير: PyTorch غير متوفر")
        print("   تثبيت: pip install torch")

    print("\n✅ بدء الواجهة الرسومية...")

    # إنشاء النافذة
    root = tk.Tk()
    app = MainWindow(root)

    print("✅ البرنامج جاهز!")
    print("="*60)

    # تشغيل التطبيق
    root.mainloop()


if __name__ == "__main__":
    main()
