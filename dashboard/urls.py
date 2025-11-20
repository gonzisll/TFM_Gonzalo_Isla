from django.urls import path
from . import views

urlpatterns = [
    path('grafo/', views.grafo, name="grafo"),
    path('terminales/', views.terminales, name="terminales"),
    path('direccionamiento/', views.direccionamiento, name="direccionamiento"),
    path('ips/', views.ips, name="ips"),

    path('launch_ttyd/', views.launch_ttyd, name='launch_ttyd'),
    path('submit_alert/', views.submit_alert, name='submit_alert'), 
    path("tabla_direcciones/", views.tabla_direcciones, name="tabla_direcciones"),
    path('nftable/<str:temp_id>/', views.nftable, name='nftable'),
    path('show_nft_rules/', views.show_nft_rules, name='show_nft_rules'),
    path("ejecutar-nftables/", views.ejecutar_nftables, name="ejecutar_nftables"),
    path("rule_timeout_deleted/", views.rule_timeout_deleted, name="rule_timeout_deleted"),  
    path('delete/table/<str:table_type>/<str:name>/', views.delete_table, name='delete_table'),

] 