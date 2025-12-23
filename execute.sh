#!/bin/bash

# Ruta al novnc_proxy
NOVNC="../noVNC/utils/novnc_proxy"

# Puerto VNC y puerto de escucha
VNC_TARGET_IDS_RECTORADO="localhost:5900"
VNC_TARGET_IDS_CPD="localhost:5901"
VNC_TARGET_KALI_INTERNO="localhost:5902"
VNC_TARGET_KALI_EXTERNO="localhost:5903"

LISTEN_PORT_IDS_EXTERNO="6079"
LISTEN_PORT_IDS_EXTERNO="6080"
LISTEN_PORT_IDS_INTERNO="6081"
LISTEN_PORT_KALI_INTERNO="6082"
LISTEN_PORT_KALI_EXTERNO="6083"

# Lanzar 4 noVNC en background
$NOVNC --vnc $VNC_TARGET_IDS_CPD --listen $LISTEN_PORT_IDS_INTERNO   &
NOVNC_PID_IDS_CPD=$!

$NOVNC --vnc $VNC_TARGET_IDS_RECTORADO --listen $LISTEN_PORT_IDS_EXTERNO   &
NOVNC_PID_IDS_RECTORADO=$!

$NOVNC --vnc $VNC_TARGET_KALI_INTERNO --listen $LISTEN_PORT_KALI_INTERNO &
NOVNC_PID_KALI_INTERNO=$!

$NOVNC --vnc $VNC_TARGET_KALI_EXTERNO --listen $LISTEN_PORT_KALI_EXTERNO &
NOVNC_PID_KALI_EXTERNO=$!


# Iniciar socket_server.py en un "hilo" (background)
python3 dashboard/socket_server.py &
SOCKET_SERVER_PID=$!

# Ejecutar servidor Django
#python manage.py runserver 0.0.0.0:8000
daphne -b 0.0.0.0 -p 8000 gns3_dashboard.asgi:application
# Cuando cierres el runserver, también matar noVNC
kill $NOVNC_PID_IDS_CPD
kill $NOVNC_PID_IDS_RECTORADO
kill $NOVNC_PID_KALI_INTERNO
kill $NOVNC_PID_KALI_EXTERNO
kill $SOCKET_SERVER_PID 2>/dev/null || true


echo "noVNC detenido"
