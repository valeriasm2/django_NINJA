from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

# Register your models here.
from .models import Department, Employee, Usuari

admin.site.register(Employee)
admin.site.register(Department)
admin.site.register(Usuari, UserAdmin)