# استخدام صورة Python مع دعم CUDA
FROM nvidia/cuda:12.2.0-runtime-ubuntu22.04

# تعيين متغيرات البيئة
ENV DEBIAN_FRONTEND=noninteractive
ENV PYTHONUNBUFFERED=1
ENV NVIDIA_VISIBLE_DEVICES=all
ENV NVIDIA_DRIVER_CAPABILITIES=compute,utility

# تحديث النظام وتثبيت المتطلبات الأساسية
RUN apt-get update && apt-get install -y \
    python3.10 \
    python3-pip \
    python3-dev \
    build-essential \
    git \
    wget \
    curl \
    && rm -rf /var/lib/apt/lists/*

# إنشاء مجلد العمل
WORKDIR /app

# نسخ ملف المتطلبات
COPY requirements.txt .

# تثبيت المكتبات Python
RUN pip3 install --no-cache-dir -r requirements.txt

# نسخ الملفات
COPY sync_server.py .
COPY gpu_vram_sync_module.py .

# إنشاء مجلد السجلات
RUN mkdir -p /app/logs

# تعيين الصلاحيات
RUN chmod +x sync_server.py

# المنفذ الافتراضي
EXPOSE 9090

# الأمر الافتراضي
CMD ["python3", "sync_server.py", "--host", "0.0.0.0", "--port", "9090"]
