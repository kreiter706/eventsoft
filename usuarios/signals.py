from django.db.models.signals import post_save
from django.dispatch import receiver
from django.core.mail import EmailMessage
from django.conf import settings
from django.template.loader import render_to_string
from django.utils.html import strip_tags

@receiver(post_save, sender=None)
def notificar_nuevo_admin_evento(sender, instance, created, **kwargs):
    from .models import AdministradorEvento
    if sender == AdministradorEvento and created:
        usuario = instance.usuario
        # Renderizar correo de bienvenida
        html_content = render_to_string('emails/bienvenida_admin_evento.html', {
            'usuario': usuario,
            'clave_acceso': usuario.password,  # Si usas set_password, deberías enviar la clave generada
        })
        text_content = strip_tags(html_content)
        email = EmailMessage(
            subject="Bienvenido como Administrador de Evento",
            body=text_content,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[usuario.email],
        )
        email.content_subtype = 'html'
        email.send()
