from django.db import models

class AlertaSuricata(models.Model):
    router = models.CharField(max_length=100)  
    count = models.IntegerField()
    time = models.DateTimeField()
    alert_type = models.CharField(max_length=200)
    category = models.CharField(max_length=200)
    severity = models.IntegerField()
    protocol = models.CharField(max_length=10)
    source = models.CharField(max_length=50)
    src_port = models.CharField(max_length=10, blank=True)
    destination = models.CharField(max_length=50)
    dest_port = models.CharField(max_length=10, blank=True)
    extra_info = models.TextField(blank=True)


class NftRule(models.Model):
    family = models.CharField(max_length=20)       # inet, ip, ip6, bridge
    table = models.CharField(max_length=50)        # filter, nat, etc.
    chain = models.CharField(max_length=50)        # input, output, forward...
    proto = models.CharField(max_length=10, blank=True, null=True)  # tcp, udp, icmp...
    source = models.CharField(max_length=100, blank=True, null=True)
    destination = models.CharField(max_length=100, blank=True, null=True)
    sport = models.CharField(max_length=20, blank=True, null=True)
    dport = models.CharField(max_length=20, blank=True, null=True)
    action = models.CharField(max_length=50)       # accept, drop, reject, etc.
    comment = models.CharField(max_length=200, blank=True, null=True)

    created = models.DateTimeField(auto_now_add=True)
