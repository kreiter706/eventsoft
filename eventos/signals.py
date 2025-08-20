from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import EvaluadorEvento
from inscripciones.models import InscripcionEvento
from django.core.mail import send_mail

@receiver(post_save, sender=EvaluadorEvento)
def notificar_estado_evaluador(sender, instance, created, **kwargs):
    if not created:
        if instance.estado == 'admitido':
            # Buscar la inscripción y clave de acceso
            inscripcion = InscripcionEvento.objects.filter(usuario=instance.evaluador.usuario, evento=instance.evento).first()
            clave = inscripcion.clave_acceso if inscripcion else None
            cuerpo = f"Has sido admitido como evaluador en el evento {instance.evento.nombre}.\n\nUsuario: {instance.evaluador.usuario.email}"
            if clave:
                cuerpo += f"\nClave de acceso: {clave}"
            else:
                cuerpo += "\nNo se encontró clave de acceso."
            send_mail(
                'Admitido como evaluador',
                cuerpo,
                'noreply@tusitio.com',
                [instance.evaluador.usuario.email],
            )
        elif instance.estado == 'rechazado':
            send_mail(
                'No admitido como evaluador',
                f'No has sido admitido como evaluador en el evento {instance.evento.nombre}.',
                'noreply@tusitio.com',
                [instance.evaluador.usuario.email],
            )