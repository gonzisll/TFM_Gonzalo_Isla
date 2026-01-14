# GNS3 Dashboard - Sistema de Monitorización y Gestión de Seguridad IPv6

Dashboard web desarrollado con Django para la monitorización en tiempo real de alertas de seguridad IPv6 generadas por Suricata IDS, gestión de reglas de firewall nftables, y visualización de topología de red en entornos GNS3.

## 📋 Descripción del Proyecto

Este proyecto forma parte de un Trabajo Final de Máster enfocado en la seguridad de redes IPv6. El dashboard proporciona:

- **Monitorización en tiempo real** de alertas de seguridad de Suricata IDS
- **Visualización de topología de red** mediante grafos interactivos (Cytoscape.js)
- **Gestión de reglas de firewall** nftables mediante interfaz web
- **Acceso remoto a máquinas virtuales** mediante noVNC
- **Automatización con Ansible** para configuración de reglas de firewall
- **Arquitectura basada en WebSockets** para actualizaciones en tiempo real

El sistema monitorea tres puntos de la red:
- **Rectorado**: IDS perimetral externo
- **CPD Interno**: IDS del Centro de Procesamiento de Datos (interno)
- **CPD Externo**: IDS del Centro de Procesamiento de Datos (externo)

## 🏗️ Arquitectura del Sistema

```
┌─────────────────────────────────────────────────────────────┐
│                    GNS3 Dashboard (Django)                  │
│                                                             │
│  ┌──────────────┐  ┌──────────────┐  ┌─────────────────┐  │
│  │   WebSocket  │  │   REST API   │  │   Web Interface │  │
│  │   (Channels) │  │   (Views)    │  │   (Templates)   │  │
│  └──────┬───────┘  └──────┬───────┘  └────────┬────────┘  │
│         │                  │                   │            │
│         └──────────────────┴───────────────────┘            │
│                            │                                │
└────────────────────────────┼────────────────────────────────┘
                             │
         ┌───────────────────┼───────────────────┐
         │                   │                   │
    ┌────▼─────┐      ┌─────▼──────┐     ┌─────▼──────┐
    │ MongoDB  │      │   Redis    │     │  Ansible   │
    │(Alertas) │      │ (Channels) │     │ (nftables) │
    └──────────┘      └────────────┘     └────────────┘
                             │
                    ┌────────┴────────┐
                    │                 │
              ┌─────▼──────┐    ┌────▼──────┐
              │  Suricata  │    │  nftables │
              │    IDS     │    │  Firewall │
              └────────────┘    └───────────┘
```

## 🚀 Tecnologías Utilizadas

### Backend
- **Django 5.2.7**: Framework web principal
- **Djongo**: Conector Django-MongoDB
- **Channels 4.1.0**: Soporte WebSocket para Django
- **Channels-Redis 4.1.0**: Backend de canales basado en Redis
- **Daphne 4.1.1**: Servidor ASGI para Django Channels
- **asgiref 3.9.1**: Especificación ASGI
- **pymongo 3.11.4**: Driver MongoDB para Python
- **redis 6.4.0**: Cliente Redis para Python
- **whitenoise**: Servir archivos estáticos en producción

### Automatización y Redes
- **ansible 12.2.0**: Automatización de configuración de firewall
- **requests 2.32.4**: Cliente HTTP para Python
- **nftables**: Firewall del kernel de Linux
- **Suricata**: Sistema de detección de intrusos (IDS)
- **GNS3**: Emulador de redes para simulación

### Frontend
- **Cytoscape.js**: Visualización de grafos de red
- **WebSocket API**: Comunicación en tiempo real
- **JavaScript**: Lógica del cliente
- **Bootstrap/CSS**: Estilado de la interfaz

### Acceso Remoto
- **noVNC**: Cliente VNC basado en web
- **TTYD**: Terminal web basado en WebSocket
- **Telnet**: Acceso a dispositivos de red

### Entorno
- **Python 3.8+**: Lenguaje de programación principal
- **SQLite**: Base de datos por defecto para Django
- **MongoDB**: Almacenamiento de alertas de Suricata

## 📦 Requisitos del Sistema

### Software Requerido

- **Sistema Operativo**: Linux (recomendado Ubuntu 20.04+ o Debian 11+)
- **Python**: 3.8 o superior
- **MongoDB**: 4.4 o superior (con Replica Set configurado)
- **Redis**: 6.0 o superior
- **GNS3**: 2.2 o superior
- **Ansible**: Para automatización de firewall
- **noVNC**: Para acceso remoto VNC
- **Git**: Para clonar el repositorio

### Servicios de Red

- **Suricata IDS**: Instalado en los routers/nodos de la red GNS3
- **nftables**: Configurado en los dispositivos que requieren firewall

## 🔧 Instalación

### 1. Clonar el Repositorio

```bash
git clone https://github.com/gonzisll/gns3_dashboard.git
cd gns3_dashboard
```

### 2. Crear Entorno Virtual

```bash
python3 -m venv venv
source venv/bin/activate  # En Windows: venv\Scripts\activate
```

### 3. Instalar Dependencias de Python

```bash
pip install --upgrade pip
pip install Django==5.2.7
pip install djongo
pip install channels==4.1.0
pip install channels-redis==4.1.0
pip install daphne==4.1.1
pip install asgiref==3.9.1
pip install pymongo==3.11.4
pip install redis==6.4.0
pip install ansible==12.2.0
pip install requests==2.32.4
pip install whitenoise
```

O crear un archivo `requirements/requirements.txt` con todas las dependencias y ejecutar:

```bash
pip install -r requirements/requirements.txt
```

### 4. Instalar y Configurar MongoDB

```bash
# Instalar MongoDB
sudo apt-get update
sudo apt-get install -y mongodb-org

# Configurar Replica Set (requerido para Change Streams)
sudo nano /etc/mongod.conf
```

Añadir o modificar la configuración de replica set:

```yaml
replication:
  replSetName: "rs0"
```

Reiniciar MongoDB e inicializar el replica set:

```bash
sudo systemctl restart mongod
mongo
> rs.initiate()
```

### 5. Instalar y Configurar Redis

```bash
sudo apt-get install redis-server
sudo systemctl start redis-server
sudo systemctl enable redis-server
```

Verificar que Redis está funcionando:

```bash
redis-cli ping  # Debería responder "PONG"
```

### 6. Configurar la Base de Datos Django

```bash
python manage.py migrate
```

### 7. Crear Usuario Administrador (Opcional)

```bash
python manage.py createsuperuser
```

### 8. Recopilar Archivos Estáticos

```bash
python manage.py collectstatic --noinput
```

### 9. Configurar Ansible

Editar el archivo de inventario de Ansible:

```bash
nano dashboard/ansible/hosts.ini
```

Configurar los hosts de los routers/dispositivos de red según tu topología GNS3.

### 10. Instalar noVNC (para acceso remoto VNC)

```bash
cd ..
git clone https://github.com/novnc/noVNC.git
cd noVNC
```

## ▶️ Ejecución

### Método 1: Servidor de Desarrollo Django

```bash
# Opción 1: Con Daphne (recomendado para WebSockets)
daphne -b 0.0.0.0 -p 8000 gns3_dashboard.asgi:application

# Opción 2: Con runserver (solo desarrollo)
python manage.py runserver 0.0.0.0:8000
```

### Método 2: Script de Ejecución Completo

El proyecto incluye un script `execute.sh` que inicia múltiples instancias de noVNC para acceso remoto a las máquinas virtuales:

```bash
chmod +x execute.sh
./execute.sh
```

Este script inicia:
- noVNC para IDS CPD (puerto 6081)
- noVNC para IDS Rectorado (puerto 6080)
- noVNC para Kali Interno (puerto 6082)
- noVNC para Kali Externo (puerto 6083)

### Acceso al Dashboard

Una vez iniciado, accede al dashboard en:

```
http://localhost:8000/
```

O desde otra máquina en la red:

```
http://<IP_DEL_SERVIDOR>:8000/
```

## 🗂️ Estructura del Proyecto

```
gns3_dashboard/
│
├── dashboard/                      # Aplicación principal de Django
│   ├── models.py                  # Modelos (AlertaSuricata, NftRule)
│   ├── views.py                   # Vistas y lógica de negocio
│   ├── urls.py                    # Rutas URL
│   ├── routing.py                 # Rutas WebSocket
│   ├── channel_layer_consumers.py # Consumidores WebSocket
│   ├── mongodb_watcher.py         # Monitoreo de cambios en MongoDB
│   ├── grafo.py                   # Generación de grafos de red
│   ├── tabla_direcciones.py       # Gestión de direcciones de red
│   │
│   ├── ansible/                   # Playbooks de Ansible
│   │   ├── hosts.ini             # Inventario de hosts
│   │   ├── execute_nftable.yml   # Ejecutar reglas nftables
│   │   ├── get_nftable.yml       # Obtener reglas nftables
│   │   └── delete_nft_rule.yml   # Eliminar reglas nftables
│   │
│   ├── static/                    # Archivos estáticos
│   │   ├── css/
│   │   ├── js/
│   │   └── json/
│   │
│   ├── templates/                 # Plantillas HTML
│   │   └── dashboard/
│   │       ├── base.html
│   │       ├── grafo.html
│   │       ├── ids.html
│   │       ├── form_nftable_rule.html
│   │       └── show_nft_rules.html
│   │
│   └── migrations/                # Migraciones de base de datos
│
├── gns3_dashboard/                # Configuración del proyecto
│   ├── settings.py               # Configuración de Django
│   ├── urls.py                   # URLs principales
│   ├── asgi.py                   # Configuración ASGI
│   └── wsgi.py                   # Configuración WSGI
│
├── attacks/                       # Archivos de ataques (PCAPs)
│
├── requirements/                  # Dependencias del proyecto
│   └── requirements.txt
│
├── staticfiles/                   # Archivos estáticos recopilados
│
├── db.sqlite3                     # Base de datos SQLite
├── manage.py                      # Script de gestión Django
├── execute.sh                     # Script de inicio con noVNC
└── README.md                      # Este archivo
```

## 🔌 Funcionalidades Principales

### 1. Monitorización de Alertas IDS

El dashboard monitorea en tiempo real las alertas generadas por Suricata IDS almacenadas en MongoDB. Utiliza MongoDB Change Streams para detectar nuevas inserciones y enviarlas inmediatamente al frontend mediante WebSockets.

**Colecciones de MongoDB:**
- `alertas_suricata_rectorado`
- `alertas_suricata_cpd_interno`
- `alertas_suricata_cpd_externo`

**Datos de cada alerta:**
- Router de origen
- Timestamp
- Tipo de alerta
- Categoría
- Severidad
- IP origen/destino
- Puertos
- Información adicional

### 2. Visualización de Topología de Red

Genera un grafo interactivo de la topología de red utilizando Cytoscape.js. Muestra:
- Nodos de red (routers, switches, hosts)
- Conexiones entre dispositivos
- Estado de los enlaces
- Direcciones IPv6 asignadas

### 3. Gestión de Reglas de Firewall (nftables)

Interfaz web para gestionar reglas de firewall nftables:
- **Crear** nuevas reglas
- **Visualizar** reglas activas
- **Eliminar** reglas existentes
- **Aplicar** reglas mediante Ansible

Las reglas se configuran especificando:
- Familia (inet, ip, ip6)
- Tabla y cadena
- Protocolo (TCP, UDP, ICMPv6, etc.)
- Origen/destino
- Puertos
- Acción (accept, drop, reject)

### 4. Acceso Remoto a Máquinas Virtuales

Integración con noVNC para acceso remoto a las máquinas virtuales de GNS3:
- IDS Rectorado
- IDS CPD Interno
- Máquinas Kali Linux (atacantes)

### 5. Terminal Web

Integración con TTYD para proporcionar acceso de terminal web a dispositivos de red.

## 🔐 Configuración de Seguridad

### Variables de Entorno de Producción

Para entornos de producción, se recomienda:

1. **Cambiar SECRET_KEY**: En [settings.py](gns3_dashboard/settings.py#L22), generar una nueva clave secreta
2. **Deshabilitar DEBUG**: Establecer `DEBUG = False`
3. **Configurar ALLOWED_HOSTS**: Añadir los dominios/IPs permitidos
4. **Usar base de datos robusta**: Migrar de SQLite a PostgreSQL/MySQL
5. **Configurar HTTPS**: Usar certificados SSL/TLS
6. **Proteger MongoDB**: Habilitar autenticación y acceso por red limitado

### Configuración de MongoDB

Asegúrate de que MongoDB esté configurado con un Replica Set:

```javascript
// En mongo shell
rs.initiate()
rs.status()
```

Esto es necesario para que funcionen los Change Streams que monitorean las alertas.

## 📊 Uso del Dashboard

### Panel de Alertas IDS

Acceder a `/ids/` para ver el panel de monitorización en tiempo real:
- Lista de alertas recientes
- Filtrado por origen (Rectorado, CPD Interno, CPD Externo)
- Detalles completos de cada alerta
- Actualización automática vía WebSocket

### Visualización de Topología

Acceder a `/grafo/` para ver el grafo de red:
- Visualización interactiva de la topología
- Zoom y navegación
- Información de nodos al hacer clic
- Exportación del grafo

### Gestión de Firewall

Acceder a `/nft/` para gestionar reglas de firewall:
- Formulario para crear nuevas reglas
- Lista de reglas activas
- Aplicación de reglas mediante Ansible
- Eliminación de reglas

## 🐛 Troubleshooting

### MongoDB Change Streams no funcionan

Verifica que MongoDB esté ejecutándose como Replica Set:

```bash
mongo --eval "rs.status()"
```

Si no está configurado, inicializa el replica set:

```bash
mongo --eval "rs.initiate()"
```

### WebSockets no conectan

1. Verifica que Redis esté ejecutándose:
   ```bash
   redis-cli ping
   ```

2. Comprueba la configuración de CHANNEL_LAYERS en [settings.py](gns3_dashboard/settings.py#L135-L143)

3. Asegúrate de usar Daphne en lugar de runserver:
   ```bash
   daphne gns3_dashboard.asgi:application
   ```

### Ansible no puede conectar con los hosts

1. Verifica el archivo [hosts.ini](dashboard/ansible/hosts.ini)
2. Comprueba la conectividad SSH con los dispositivos
3. Asegúrate de tener las claves SSH configuradas

### Errores de permisos con nftables

Las operaciones de nftables requieren privilegios root. Configura sudoers o ejecuta los playbooks con privilegios adecuados.

## 📝 Desarrollo

### Añadir Nuevos Routers

1. Actualizar `dashboard/ansible/hosts.ini` con el nuevo router
2. Modificar `dashboard/mongodb_watcher.py` para añadir una nueva colección
3. Actualizar `dashboard/grafo.py` con el nuevo nodo
4. Crear la colección correspondiente en MongoDB

### Extender el Modelo de Datos

Modificar [dashboard/models.py](dashboard/models.py) y ejecutar:

```bash
python manage.py makemigrations
python manage.py migrate
```

## 📄 Licencias y Bibliotecas

### Dependencias Python
- Django 5.2.7 - BSD License
- Djongo - BSD License
- Channels 4.1.0 - BSD License
- Channels-Redis 4.1.0 - BSD License
- Daphne 4.1.1 - BSD License
- asgiref 3.9.1 - BSD License
- pymongo 3.11.4 - Apache License 2.0
- redis 6.4.0 - MIT License
- ansible 12.2.0 - GPL v3+
- requests 2.32.4 - Apache License 2.0
- whitenoise - MIT License

### Tecnologías Frontend
- Cytoscape.js - MIT License
- WebSocket API - W3C Standard
- JavaScript - Estándar ECMAScript

### Herramientas de Red y Seguridad
- GNS3 - GPL v3
- nftables - GPL v2
- Suricata - GPL v2

### Acceso Remoto
- noVNC - MPL 2.0
- TTYD - MIT License

### Entorno
- Python 3.8+ - PSF License

## 👥 Contribuciones

Este proyecto es parte de un Trabajo Final de Máster. Para contribuciones o sugerencias, contacta con el autor.

## 📧 Contacto

- **Autor**: Gonzalo
- **Repositorio**: https://github.com/gonzisll/gns3_dashboard
- **Rama Principal**: main
- **Rama de Desarrollo**: develop

## 🎓 Créditos

Proyecto desarrollado como parte del Trabajo Final de Máster en el ámbito de la seguridad de redes IPv6.

---

**Nota**: Este README asume un entorno de desarrollo/investigación. Para despliegues en producción, se deben implementar medidas de seguridad adicionales y seguir las mejores prácticas de Django.
