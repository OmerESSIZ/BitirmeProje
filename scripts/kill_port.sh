#!/bin/bash
port=${1:-8501}
pid=$(lsof -ti:$port)
if [ -z "$pid" ]; then
  echo "Port $port üzerinde çalışan işlem bulunamadı."
else
  echo "Port $port (PID: $pid) kapatılıyor..."
  kill -9 $pid
  echo "İşlem sonlandırıldı."
fi
