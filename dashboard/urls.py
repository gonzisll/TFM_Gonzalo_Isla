from django.urls import path
from . import views

urlpatterns = [
    #principales
    path('grafo/', views.grafo, name="grafo"),
    
    path('ids/', views.ids, name="ids"),

    path('launch_ttyd/', views.launch_ttyd, name='launch_ttyd'), #mostrar terminales
    path('form_submit_alert/', views.form_submit_alert, name='form_submit_alert'), #recibir alertas suricata
    path("tabla_direcciones/", views.tabla_direcciones, name="tabla_direcciones"), #tabla direcciones ip

    # NFTables
    path('nftable/<str:temp_id>/', views.nftable, name='nftable'), 
    path('show_nft_rules/', views.show_nft_rules, name='show_nft_rules'), #mostrar reglas
    path("ejecutar-nftables/", views.ejecutar_nftables, name="ejecutar_nftables"), #crear nuevas reglas
    path("rule_timeout_deleted/", views.rule_timeout_deleted, name="rule_timeout_deleted"),   #timeout reglas
    path('delete/rule/<str:host>/<str:table_type>/<str:name>/<str:chain_name>/<str:handle>/', views.delete_rule, name='delete_rule'), #llamada a eliminar regla botón
    path("clear_alerts/", views.clear_alerts, name="clear_alerts"),

] 