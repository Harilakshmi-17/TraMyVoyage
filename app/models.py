from django.db import models
from django.contrib.auth.models import User


# Create your models here.


class Authority(models.Model):
    USER = models.OneToOneField(User, on_delete=models.CASCADE)
    first_name = models.CharField(max_length=255)
    last_name = models.CharField(max_length=255)
    email = models.CharField(max_length=255)
    phone = models.CharField(max_length=255)
    place = models.CharField(max_length=255)
    department = models.CharField(max_length=255)



class Ship_Owner(models.Model):
    USER = models.OneToOneField(User, on_delete=models.CASCADE)
    first_name = models.CharField(max_length=255)
    last_name = models.CharField(max_length=255)
    email = models.CharField(max_length=255)
    phone = models.CharField(max_length=255)
    address = models.CharField(max_length=255)
    proof = models.FileField(upload_to='ship_owner_proof/', null=True, blank=True)
    approval_status = models.CharField(max_length=20, choices=[('pending', 'Pending'), ('approved', 'Approved'),
                                                               ('rejected', 'Rejected')], default='pending')


class Ship_Details(models.Model):
    SHIP_OWNER = models.ForeignKey(Ship_Owner, on_delete=models.CASCADE)
    ship_name = models.CharField(max_length=255)
    type = models.CharField(max_length=255)
    registration_no = models.CharField(max_length=255)
    length = models.CharField(max_length=255)
    width = models.CharField(max_length=255)
    built_year = models.CharField(max_length=255)
    engine_type = models.CharField(max_length=255)
    image = models.FileField(upload_to='ship_image/', null=True, blank=True)
    insurance_file = models.FileField(upload_to='insurance/', null=True, blank=True)
    certificate_file = models.FileField(upload_to='certificate/', null=True, blank=True)
    

class Complaint(models.Model):
    USER = models.ForeignKey(User, on_delete=models.CASCADE)
    title = models.CharField(max_length=255)
    description = models.CharField(max_length=255)
    reply = models.CharField(max_length=255, blank=True, null=True)
    date = models.CharField(max_length=255)




class Detection(models.Model):
    video_name = models.CharField(max_length=255)
    detected_by = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    ship_type = models.CharField(max_length=255, null=True, blank=True)
    confidence = models.FloatField(null=True, blank=True)
    persons_detected = models.IntegerField(default=0)
    border_violation = models.BooleanField(default=False)
    violation_type = models.CharField(max_length=255, null=True, blank=True)
    border_orientation = models.CharField(max_length=50, null=True, blank=True)
    frame_number = models.IntegerField(null=True, blank=True)
    frame_image = models.ImageField(upload_to='detection_frames/', null=True, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)