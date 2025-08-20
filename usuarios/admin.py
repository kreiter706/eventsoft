from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import Usuario, Participante, Evaluador, AdministradorEvento, Asistente

class CustomUserAdmin(UserAdmin):
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('username', 'email', 'password1', 'password2', 'first_name', 'last_name', 'rol'),
        }),
    )
    fieldsets = (
        (None, {'fields': ('username', 'email', 'password', 'first_name', 'last_name', 'rol')}),
    )
    list_display = ('username', 'email', 'first_name', 'last_name', 'rol', 'is_staff')

admin.site.register(Usuario, CustomUserAdmin)
admin.site.register(Participante)
admin.site.register(Evaluador)
admin.site.register(AdministradorEvento)
admin.site.register(Asistente)