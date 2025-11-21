from django.urls import path
from . import views

urlpatterns = [
    #principales
    path('grafo/', views.grafo, name="grafo"),
    path('terminales/', views.terminales, name="terminales"),
    
    path('ips/', views.ips, name="ips"),

    path('launch_ttyd/', views.launch_ttyd, name='launch_ttyd'), #mostrar terminales
    path('form_submit_alert/', views.form_submit_alert, name='form_submit_alert'), #recibir alertas suricata
    path("tabla_direcciones/", views.tabla_direcciones, name="tabla_direcciones"), #tabla direcciones ip

    # NFTables
    path('nftable/<str:temp_id>/', views.nftable, name='nftable'), 
    path('show_nft_rules/', views.show_nft_rules, name='show_nft_rules'), #mostrar reglas
    path("ejecutar-nftables/", views.ejecutar_nftables, name="ejecutar_nftables"), #crear nuevas reglas
    path("rule_timeout_deleted/", views.rule_timeout_deleted, name="rule_timeout_deleted"),   #timeout reglas
    path('delete/table/<str:table_type>/<str:name>/', views.delete_table, name='delete_table'), #llamada a eliminar tabla botón

] 