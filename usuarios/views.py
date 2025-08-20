from eventos.forms import PresentacionEventoForm
from eventos.models import PresentacionEvento
# ----------- Subir presentaciones PDF -----------

from django.contrib.auth.decorators import login_required
@login_required
def subir_presentacion_evento(request, evento_id):
    if request.user.rol != 'admin':
        messages.error(request, "No tienes permisos para subir presentaciones.")
        return redirect('/usuarios/login/')
    evento = get_object_or_404(Evento, id=evento_id)
    if request.method == 'POST':
        form = PresentacionEventoForm(request.POST, request.FILES)
        if form.is_valid():
            presentacion = form.save(commit=False)
            presentacion.evento = evento
            presentacion.save()
            messages.success(request, "Presentación subida exitosamente.")
            return redirect('subir_presentacion_evento', evento_id=evento.id)
    else:
        form = PresentacionEventoForm()
    return render(request, 'usuarios/subir_presentacion_evento.html', {'form': form, 'evento': evento})
from eventos.models import Evento

from django.contrib.auth.decorators import login_required
from django.contrib import messages

@login_required
def lista_eventos_configurar_certificados(request):
    if not hasattr(request.user, 'rol') or request.user.rol != 'admin':
        storage = messages.get_messages(request)
        list(storage)
        return redirect('/usuarios/login/')
    eventos = Evento.objects.all().order_by('-fecha_inicio')
    return render(request, 'usuarios/lista_eventos_configurar_certificados.html', {'eventos': eventos})
# ...existing code...
from django.shortcuts import render, get_object_or_404, redirect
from eventos.forms import ConfiguracionCertificadoEventoForm
from eventos.models import ConfiguracionCertificadoEvento, Evento

def configurar_certificados_evento(request, evento_id):
    if not request.user.is_authenticated or getattr(request.user, 'rol', None) != 'admin':
        from django.http import HttpResponse
        return HttpResponse('No tienes permisos para configurar certificados.', status=403)
    evento = get_object_or_404(Evento, id=evento_id)
    try:
        config = evento.configuracion_certificado
    except ConfiguracionCertificadoEvento.DoesNotExist:
        config = None

    if request.method == 'POST':
        form = ConfiguracionCertificadoEventoForm(request.POST, instance=config)
        if form.is_valid():
            config = form.save(commit=False)
            config.evento = evento
            config.save()
            return render(request, 'usuarios/configurar_certificados_evento.html', {
                'form': form,
                'evento_id': evento_id,
                'guardado': True
            })
    else:
        form = ConfiguracionCertificadoEventoForm(instance=config)

    return render(request, 'usuarios/configurar_certificados_evento.html', {
        'form': form,
        'evento_id': evento_id
    })
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.contrib import messages
from django.contrib.auth.views import LoginView
from .forms import CrearUsuarioForm, ProgramacionEventoForm
from eventos.models import InfoTecnicaEvento
from eventos.models import EvaluadorEvento
from django.contrib.auth import authenticate, login
from django.shortcuts import render, redirect
from django.contrib import messages
from eventos.forms import PreinscripcionParticipanteForm
from .models import Usuario, Participante, Evaluador, Asistente, AdministradorEvento
from inscripciones.models import InscripcionEvento
from documentos.models import DocumentoParticipante
from eventos.models import Evento
from proyectos.models import Proyecto
from inscripciones.models import InscripcionEvento
from documentos.models import DocumentoParticipante
from eventos.forms import PreinscripcionEvaluadorForm
from django.contrib.auth.decorators import login_required
from evaluaciones.models import Evaluacion
import secrets
from PIL import Image
from io import BytesIO
import qrcode
from reportlab.pdfgen import canvas
from django.http import HttpResponse
from django import forms
from django import forms
class EmailAuthenticationForm(forms.Form):
    email = forms.EmailField(label="Correo electrónico")
    password = forms.CharField(label="Contraseña", widget=forms.PasswordInput)
    
# ----------- Vistas de autenticación y perfiles -----------



class CustomLoginView(LoginView):
    def get_success_url(self):
        user = self.request.user
        if user.rol == 'superadmin':
            return reverse('inicio_superadmin')
        elif user.rol == 'admin':
            return reverse('inicio_admin')
        elif user.rol == 'participante':
            return reverse('mis_inscripciones')
        elif user.rol == 'evaluador':
            return reverse('inicio_evaluador')
        elif user.rol == 'asistente':
            return reverse('inicio_asistente')
        return super().get_success_url()

@login_required
def perfil_participante(request):
    usuario = request.user
    if usuario.rol != 'participante':
        storage = messages.get_messages(request)
        list(storage)
        return redirect('/usuarios/login/')
    documentos = DocumentoParticipante.objects.filter(inscripcion__usuario=usuario)
    return render(request, 'usuarios/perfil_participante.html', {'usuario': usuario, 'documentos': documentos})

@login_required
def perfil_asistente(request):
    usuario = request.user
    if usuario.rol != 'asistente':
        storage = messages.get_messages(request)
        list(storage)
        return redirect('/usuarios/login/')
    from inscripciones.models import InscripcionEvento
    inscripciones = InscripcionEvento.objects.filter(usuario=usuario)
    return render(request, 'usuarios/perfil_asistente.html', {'usuario': usuario, 'inscripciones': inscripciones})

# ----------- Vistas de usuario -----------

from django.contrib import messages
from django.contrib.auth.decorators import login_required

@login_required
def editar_cuenta_asistente(request):
    user = request.user
    if user.rol != 'asistente':
        storage = messages.get_messages(request)
        list(storage)
        return redirect('/usuarios/login/')
    if request.method == 'POST':
        nombre = request.POST.get('nombre')
        email = request.POST.get('email')
        password = request.POST.get('password')
        cambios = False
        if nombre and nombre != user.first_name:
            user.first_name = nombre
            cambios = True
        if email and email != user.email:
            user.email = email
            cambios = True
        if password:
            user.set_password(password)
            cambios = True
        if cambios:
            user.save()
            messages.success(request, 'Datos actualizados correctamente.')
            # Si cambió la contraseña, es recomendable volver a iniciar sesión
            from django.contrib.auth import update_session_auth_hash
            if password:
                update_session_auth_hash(request, user)
        return redirect('perfil_asistente')
    return render(request, 'usuarios/editar_cuenta_asistente.html', {'user': user})

def crear_usuario(request):
    if request.method == 'POST':
        form = CrearUsuarioForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.set_password(form.cleaned_data['password'])
            user.save()
            rol = form.cleaned_data['rol']
            if rol == 'participante':
                Participante.objects.create(usuario=user)
            elif rol == 'evaluador':
                Evaluador.objects.create(usuario=user)
            elif rol == 'asistente':
                Asistente.objects.create(usuario=user)
            elif rol == 'admin_evento':
                AdministradorEvento.objects.create(usuario=user)
            return redirect('listar_usuarios')
    else:
        form = CrearUsuarioForm()
    return render(request, 'usuarios/crear_usuario.html', {'form': form})

def listar_usuarios(request):
    usuarios = Usuario.objects.all()
    return render(request, 'usuarios/listar_usuarios.html', {'usuarios': usuarios})

def editar_usuario(request, usuario_id):
    usuario = get_object_or_404(Usuario, id=usuario_id)
    if request.method == 'POST':
        form = CrearUsuarioForm(request.POST, instance=usuario)
        if form.is_valid():
            form.save()
            return redirect('listar_usuarios')
    else:
        form = CrearUsuarioForm(instance=usuario)
    return render(request, 'usuarios/editar_usuario.html', {'form': form, 'usuario': usuario})

# ----------- Vistas de inscripciones (participante y asistente) -----------
@login_required
def mis_inscripciones(request):
    usuario = request.user
    inscripciones = InscripcionEvento.objects.filter(usuario=usuario)
    return render(request, 'usuarios/mis_inscripciones.html', {'inscripciones': inscripciones})

@login_required
def crear_inscripcion_participante(request, evento_id):
    usuario = request.user
    evento = get_object_or_404(Evento, id=evento_id)
    usuario.rol = 'participante'
    usuario.save()
    inscripcion, created = InscripcionEvento.objects.get_or_create(usuario=usuario, evento=evento)
    return redirect('editar_preinscripcion_participante', evento_id=evento.id, usuario_id=usuario.id)

@login_required
def editar_preinscripcion_participante(request, evento_id, usuario_id):
    evento = get_object_or_404(Evento, id=evento_id)
    usuario = get_object_or_404(Usuario, id=usuario_id)
    if request.user.rol != 'participante' or request.user.id != usuario.id:
        storage = messages.get_messages(request)
        list(storage)
        return redirect('/usuarios/login/')
    inscripcion = get_object_or_404(InscripcionEvento, usuario=usuario, evento=evento)
    documento_participante = DocumentoParticipante.objects.filter(inscripcion=inscripcion).first()
    if request.method == 'POST':
        form = PreinscripcionParticipanteForm(request.POST, request.FILES)
        if form.is_valid():
            usuario.first_name = form.cleaned_data['nombre']
            usuario.email = form.cleaned_data['correo']
            usuario.rol = 'participante'
            # Generar siempre una nueva clave de acceso
            import secrets
            clave_generada = secrets.token_urlsafe(8)
            usuario.set_password(clave_generada)
            usuario.save()
            if documento_participante:
                documento_participante.archivo = form.cleaned_data['documento']
                documento_participante.save()
            else:
                DocumentoParticipante.objects.create(
                    inscripcion=inscripcion,
                    archivo=form.cleaned_data['documento'],
                    descripcion="Documento de preinscripción"
                )
            mensaje = f"¡Preinscripción exitosa!\nEvento: {evento.nombre}\n\nTu clave de acceso es: {clave_generada}\n\nGuárdala en un lugar seguro."
            return render(request, 'usuarios/preinscripcion_exitosa.html', {'evento': evento, 'mensaje': mensaje})
    else:
        form = PreinscripcionParticipanteForm(initial={
            'nombre': usuario.first_name,
            'correo': usuario.email,
        })
    return render(request, 'usuarios/editar_preinscripcion.html', {'form': form, 'evento': evento})

@login_required
def crear_inscripcion_asistente(request, evento_id):
    usuario = request.user
    evento = get_object_or_404(Evento, id=evento_id)
    usuario.rol = 'asistente'
    usuario.save()
    inscripcion, created = InscripcionEvento.objects.get_or_create(usuario=usuario, evento=evento)
    return redirect('editar_preinscripcion_asistente', evento_id=evento.id, usuario_id=usuario.id)

@login_required
def editar_preinscripcion_asistente(request, evento_id, usuario_id):
    usuario = get_object_or_404(Usuario, id=usuario_id)
    if request.user.rol != 'asistente' or request.user.id != usuario.id:
        messages.error(request, "No tienes permisos para ver esta página.")
        return redirect('/usuarios/login/')
    evento = get_object_or_404(Evento, id=evento_id)
    inscripcion = get_object_or_404(InscripcionEvento, usuario=usuario, evento=evento)
    if request.method == 'POST':
        return render(request, 'usuarios/preinscripcion_exitosa.html', {'evento': evento, 'mensaje': '¡Preinscripción modificada exitosamente!'})
    return render(request, 'usuarios/editar_preinscripcion_asistente.html', {'evento': evento, 'usuario': usuario})

@login_required
def cancelar_preinscripcion(request, evento_id, usuario_id):
    if request.user.rol != 'participante' or request.user.id != int(usuario_id):
        messages.error(request, "No tienes permisos para ver esta página.")
        return redirect('/usuarios/login/')
    inscripcion = InscripcionEvento.objects.filter(evento_id=evento_id, usuario_id=usuario_id).first()
    if inscripcion:
        inscripcion.delete()
        messages.success(request, "Preinscripción cancelada exitosamente.")
    else:
        messages.error(request, "No se encontró la preinscripción.")
    return redirect('mis_inscripciones')

@login_required
def cancelar_preinscripcion_asistente(request, evento_id, usuario_id):
    if request.user.rol != 'asistente' or request.user.id != int(usuario_id):
        messages.error(request, "No tienes permisos para ver esta página.")
        return redirect('/usuarios/login/')
    inscripcion = InscripcionEvento.objects.filter(evento_id=evento_id, usuario_id=usuario_id).first()
    if inscripcion:
        inscripcion.delete()
        messages.success(request, "Preinscripción cancelada exitosamente.")
    else:
        messages.error(request, "No se encontró la preinscripción.")
    return redirect('mis_inscripciones')

# ----------- Vistas de descarga de comprobantes -----------

@login_required
def previsualizar_certificado_evento(request, evento_id):
    from eventos.models import Evento, ConfiguracionCertificadoEvento
    evento = get_object_or_404(Evento, id=evento_id)
    try:
        config = evento.configuracion_certificado
    except ConfiguracionCertificadoEvento.DoesNotExist:
        config = None
    buffer = BytesIO()
    p = canvas.Canvas(buffer)
    p.setFont("Helvetica-Bold", 18)
    p.drawString(100, 800, "Certificado de Ejemplo")
    p.setFont("Helvetica", 12)
    nombre_evento = config.nombre_evento if config and config.nombre_evento else evento.nombre
    fecha_inicio = config.fecha_inicio_evento if config and config.fecha_inicio_evento else evento.fecha_inicio
    fecha_fin = config.fecha_fin_evento if config and config.fecha_fin_evento else evento.fecha_fin
    lugar = config.lugar_evento if config and config.lugar_evento else evento.lugar
    organizador = config.organizador_evento if config and config.organizador_evento else "Organización del evento"
    mensaje = config.mensaje_certificado if config and config.mensaje_certificado else ""
    p.drawString(100, 770, f"Evento: {nombre_evento}")
    p.drawString(100, 750, f"Fecha de inicio: {fecha_inicio}")
    p.drawString(100, 730, f"Fecha de finalización: {fecha_fin}")
    p.drawString(100, 710, f"Lugar: {lugar}")
    p.drawString(100, 690, f"Organizador: {organizador}")
    p.drawString(100, 670, f"Nombre ejemplo: Juan Pérez (juan@example.com)")
    if mensaje:
        p.setFont("Helvetica-Oblique", 12)
        p.drawString(100, 650, mensaje)
        p.setFont("Helvetica", 12)
    qr_data = f"Evento: {nombre_evento} | Nombre: Juan Pérez | Email: juan@example.com | Previsualización"
    qr_img = qrcode.make(qr_data)
    qr_buffer = BytesIO()
    qr_img.save(qr_buffer, format='PNG')
    qr_buffer.seek(0)
    qr_pil = Image.open(qr_buffer)
    p.drawInlineImage(qr_pil, 100, 550, 100, 100)
    p.showPage()
    p.save()
    buffer.seek(0)
    return HttpResponse(buffer, content_type='application/pdf')
def descargar_certificado_participante(request, inscripcion_id):
    inscripcion = get_object_or_404(InscripcionEvento, id=inscripcion_id, usuario=request.user)
    if request.user.rol != 'participante':
        return HttpResponse("No tienes permiso para descargar el certificado.", status=403)
    if inscripcion.estado != 'admitido':
        return HttpResponse("No tienes permiso para descargar el certificado.", status=403)
    # Obtener configuración personalizada del certificado
    try:
        config = inscripcion.evento.configuracion_certificado
    except Exception:
        config = None
    buffer = BytesIO()
    p = canvas.Canvas(buffer)
    p.setFont("Helvetica-Bold", 18)
    p.drawString(100, 800, "Certificado de Participación")
    p.setFont("Helvetica", 12)
    nombre_evento = config.nombre_evento if config and config.nombre_evento else inscripcion.evento.nombre
    fecha_inicio = config.fecha_inicio_evento if config and config.fecha_inicio_evento else inscripcion.evento.fecha_inicio
    fecha_fin = config.fecha_fin_evento if config and config.fecha_fin_evento else inscripcion.evento.fecha_fin
    lugar = config.lugar_evento if config and config.lugar_evento else inscripcion.evento.lugar
    organizador = config.organizador_evento if config and config.organizador_evento else "Organización del evento"
    mensaje = config.mensaje_certificado if config and config.mensaje_certificado else ""
    p.drawString(100, 770, f"Evento: {nombre_evento}")
    p.drawString(100, 750, f"Fecha de inicio: {fecha_inicio}")
    p.drawString(100, 730, f"Fecha de finalización: {fecha_fin}")
    p.drawString(100, 710, f"Lugar: {lugar}")
    p.drawString(100, 690, f"Organizador: {organizador}")
    p.drawString(100, 670, f"Participante: {inscripcion.usuario.first_name} {inscripcion.usuario.last_name} ({inscripcion.usuario.email})")
    if mensaje:
        p.setFont("Helvetica-Oblique", 12)
        p.drawString(100, 650, mensaje)
        p.setFont("Helvetica", 12)
    qr_data = f"Evento: {nombre_evento} | Participante: {inscripcion.usuario.first_name} {inscripcion.usuario.last_name} | Email: {inscripcion.usuario.email} | Estado: {inscripcion.estado}"
    qr_img = qrcode.make(qr_data)
    qr_buffer = BytesIO()
    qr_img.save(qr_buffer, format='PNG')
    qr_buffer.seek(0)
    qr_pil = Image.open(qr_buffer)
    p.drawInlineImage(qr_pil, 100, 550, 100, 100)
    p.showPage()
    p.save()
    buffer.seek(0)
    return HttpResponse(buffer, content_type='application/pdf')
def descargar_certificado_asistente(request, inscripcion_id):
    inscripcion = get_object_or_404(InscripcionEvento, id=inscripcion_id, usuario=request.user)
    if inscripcion.estado != 'admitido':
        return HttpResponse("No tienes permiso para descargar el certificado.", status=403)
    # Obtener configuración personalizada del certificado
    try:
        config = inscripcion.evento.configuracion_certificado
    except ConfiguracionCertificadoEvento.DoesNotExist:
        config = None
    buffer = BytesIO()
    p = canvas.Canvas(buffer)
    p.setFont("Helvetica-Bold", 18)
    p.drawString(100, 800, "Certificado de Asistencia")
    p.setFont("Helvetica", 12)
    nombre_evento = config.nombre_evento if config and config.nombre_evento else inscripcion.evento.nombre
    fecha_inicio = config.fecha_inicio_evento if config and config.fecha_inicio_evento else inscripcion.evento.fecha_inicio
    fecha_fin = config.fecha_fin_evento if config and config.fecha_fin_evento else inscripcion.evento.fecha_fin
    lugar = config.lugar_evento if config and config.lugar_evento else inscripcion.evento.lugar
    organizador = config.organizador_evento if config and config.organizador_evento else "Organización del evento"
    mensaje = config.mensaje_certificado if config and config.mensaje_certificado else ""
    p.drawString(100, 770, f"Evento: {nombre_evento}")
    p.drawString(100, 750, f"Fecha de inicio: {fecha_inicio}")
    p.drawString(100, 730, f"Fecha de finalización: {fecha_fin}")
    p.drawString(100, 710, f"Lugar: {lugar}")
    p.drawString(100, 690, f"Organizador: {organizador}")
    p.drawString(100, 670, f"Asistente: {inscripcion.usuario.first_name} {inscripcion.usuario.last_name} ({inscripcion.usuario.email})")
    if mensaje:
        p.setFont("Helvetica-Oblique", 12)
        p.drawString(100, 650, mensaje)
        p.setFont("Helvetica", 12)
    qr_data = f"Evento: {nombre_evento} | Asistente: {inscripcion.usuario.first_name} {inscripcion.usuario.last_name} | Email: {inscripcion.usuario.email} | Estado: {inscripcion.estado}"
    qr_img = qrcode.make(qr_data)
    qr_buffer = BytesIO()
    qr_img.save(qr_buffer, format='PNG')
    qr_buffer.seek(0)
    qr_pil = Image.open(qr_buffer)
    p.drawInlineImage(qr_pil, 100, 550, 100, 100)
    p.showPage()
    p.save()
    buffer.seek(0)
    return HttpResponse(buffer, content_type='application/pdf')
def descargar_comprobante(request, inscripcion_id):
    inscripcion = get_object_or_404(InscripcionEvento, id=inscripcion_id, usuario=request.user)
    data = f"Inscripción: {inscripcion.id} - Evento: {inscripcion.evento.nombre} - Usuario: {inscripcion.usuario.email}"
    qr = qrcode.make(data)
    buffer = BytesIO()
    qr.save(buffer, format='PNG')
    buffer.seek(0)
    return HttpResponse(buffer, content_type='image/png')

@login_required
def descargar_comprobante_asistente(request, inscripcion_id):
    inscripcion = get_object_or_404(InscripcionEvento, id=inscripcion_id, usuario=request.user)
    if request.user.rol != 'asistente':
        return HttpResponse("No tienes permiso para descargar el comprobante.", status=403)
    if inscripcion.estado != 'admitido':
        return HttpResponse("No tienes permiso para descargar el comprobante.", status=403)
    buffer = BytesIO()
    p = canvas.Canvas(buffer)
    p.setFont("Helvetica", 14)
    p.drawString(100, 810, f"Comprobante de inscripción")
    p.setFont("Helvetica", 12)
    p.drawString(100, 790, f"Has sido aceptado en el evento: {inscripcion.evento.nombre}")
    p.drawString(100, 770, f"Fecha de inicio: {inscripcion.evento.fecha_inicio}")
    p.drawString(100, 750, f"Fecha de finalización: {inscripcion.evento.fecha_fin}")
    p.drawString(100, 730, f"Lugar: {inscripcion.evento.lugar}")
    p.drawString(100, 710, f"Asistente: {inscripcion.usuario.first_name},{inscripcion.usuario.last_name} ({inscripcion.usuario.email})")
    qr_data = f"Evento: {inscripcion.evento.nombre} | Asistente: {inscripcion.usuario.first_name} {inscripcion.usuario.last_name} | Email: {inscripcion.usuario.email} | Estado: {inscripcion.estado}"
    qr_img = qrcode.make(qr_data)
    qr_buffer = BytesIO()
    qr_img.save(qr_buffer, format='PNG')
    qr_buffer.seek(0)
    qr_pil = Image.open(qr_buffer)
    p.drawInlineImage(qr_pil, 100, 600, 100, 100)
    p.showPage()
    p.save()
    buffer.seek(0)
    return HttpResponse(buffer, content_type='application/pdf')

# ----------- Vistas por rol -----------

@login_required
def inicio_superadmin(request):
    return render(request, 'usuarios/inicio_superadmin.html')


def vista_admin(request):
    if request.user.rol != 'admin':
        return HttpResponse("No tienes permisos para acceder a esta página.", status=403)
    # Lógica solo para admin
    return render(request, 'usuarios/inicio_admin.html')
@login_required
def inicio_admin(request):
    if request.user.rol != 'admin':
        messages.error(request, "No tienes permisos para ver esta página.")
        return redirect('/usuarios/login/')
    eventos = Evento.objects.all()
    return render(request, 'usuarios/inicio_admin.html', {'eventos': eventos})

# ----------- Flujo multi-paso para envío de correos -----------
from django.core.mail import send_mail
from django.conf import settings
from django.views.decorators.http import require_http_methods

@login_required
def seleccionar_evento_envio_correo(request):
    if request.user.rol != 'admin':
        messages.error(request, "No tienes permisos para esta acción.")
        return redirect('inicio_admin')
    eventos = Evento.objects.all()
    return render(request, 'usuarios/seleccionar_evento_envio_correo.html', {'eventos': eventos})

@login_required
def seleccionar_rol_envio_correo(request, evento_id):
    if request.user.rol != 'admin':
        messages.error(request, "No tienes permisos para esta acción.")
        return redirect('inicio_admin')
    evento = get_object_or_404(Evento, id=evento_id)
    # Puedes personalizar los roles disponibles aquí
    roles = [
        ('participante', 'Participantes'),
        ('evaluador', 'Evaluadores'),
        ('asistente', 'Asistentes'),
    ]
    return render(request, 'usuarios/seleccionar_rol_envio_correo.html', {'evento': evento, 'roles': roles})

@login_required
def seleccionar_usuarios_envio_correo(request, evento_id, rol):
    if request.user.rol != 'admin':
        messages.error(request, "No tienes permisos para esta acción.")
        return redirect('inicio_admin')
    evento = get_object_or_404(Evento, id=evento_id)
    usuarios = []
    if rol == 'participante':
        inscripciones = InscripcionEvento.objects.filter(evento=evento, usuario__rol='participante')
        usuarios = [insc.usuario for insc in inscripciones]
    elif rol == 'evaluador':
        from eventos.models import EvaluadorEvento
        rels = EvaluadorEvento.objects.filter(evento=evento)
        usuarios = [rel.evaluador.usuario for rel in rels]
    elif rol == 'asistente':
        inscripciones = InscripcionEvento.objects.filter(evento=evento, usuario__rol='asistente')
        usuarios = [insc.usuario for insc in inscripciones]
    if request.method == 'POST':
        seleccionados = request.POST.getlist('usuarios')
        request.session['envio_correo_usuarios'] = seleccionados
        request.session['envio_correo_evento_id'] = evento_id
        request.session['envio_correo_rol'] = rol
        return redirect('redactar_envio_correo')
    return render(request, 'usuarios/seleccionar_usuarios_envio_correo.html', {'evento': evento, 'usuarios': usuarios, 'rol': rol})

@login_required
def redactar_envio_correo(request):
    if request.user.rol != 'admin':
        messages.error(request, "No tienes permisos para esta acción.")
        return redirect('inicio_admin')
    usuarios_ids = request.session.get('envio_correo_usuarios', [])
    evento_id = request.session.get('envio_correo_evento_id')
    rol = request.session.get('envio_correo_rol')
    if not usuarios_ids or not evento_id or not rol:
        messages.error(request, "Faltan datos para el envío de correos.")
        return redirect('inicio_admin')
    evento = get_object_or_404(Evento, id=evento_id)
    usuarios = Usuario.objects.filter(id__in=usuarios_ids)
    if request.method == 'POST':
        asunto = request.POST.get('asunto')
        mensaje = request.POST.get('mensaje')
        emails = [u.email for u in usuarios]
        send_mail(
            asunto,
            mensaje,
            settings.DEFAULT_FROM_EMAIL if hasattr(settings, 'DEFAULT_FROM_EMAIL') else None,
            emails,
            fail_silently=False
        )
        messages.success(request, f"Correos enviados a {len(emails)} usuarios.")
        # Limpiar sesión
        for key in ['envio_correo_usuarios', 'envio_correo_evento_id', 'envio_correo_rol']:
            if key in request.session:
                del request.session[key]
        return redirect('inicio_admin')
    return render(request, 'usuarios/redactar_envio_correo.html', {'evento': evento, 'usuarios': usuarios, 'rol': rol})

# ----------- Crear y editar eventos -----------
from eventos.forms import EventoForm

@login_required
def crear_evento(request):
    if request.user.rol != 'admin':
        messages.error(request, "No tienes permisos para crear eventos.")
        return redirect('inicio_admin')
    if request.method == 'POST':
        form = EventoForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Evento creado exitosamente.")
            return redirect('inicio_admin')
    else:
        form = EventoForm()
    return render(request, 'usuarios/crear_evento.html', {'form': form})

@login_required
def editar_evento(request, evento_id):
    if request.user.rol != 'admin':
        messages.error(request, "No tienes permisos para editar eventos.")
        return redirect('inicio_admin')
    evento = get_object_or_404(Evento, id=evento_id)
    if request.method == 'POST':
        form = EventoForm(request.POST, instance=evento)
        if form.is_valid():
            form.save()
            messages.success(request, "Evento editado exitosamente.")
            return redirect('inicio_admin')
    else:
        form = EventoForm(instance=evento)
    return render(request, 'usuarios/editar_evento.html', {'form': form, 'evento': evento})
@login_required
def lista_eventos_evaluadores(request):
    if request.user.rol != 'admin':
        messages.error(request, "No tienes permisos para ver esta página.")
        return redirect('/usuarios/login/')
    eventos = Evento.objects.all()
    # Solo mostrar evaluadores con estado pendiente
    for evento in eventos:
        evento.evaluadores_pendientes = evento.evaluadores_asignados.filter(estado='pendiente')
    return render(request, 'usuarios/lista_eventos_evaluadores.html', {'eventos': eventos})

# filepath: c:\Users\laspi\OneDrive\Desktop\PROYECTO DJANGO EVENTSOFT V10\eventsoft\usuarios\views.py
@login_required
def inicio_evaluador(request):
    evaluador = request.user.evaluador  # Suponiendo que el usuario tiene un perfil de evaluador
    evaluador_eventos = EvaluadorEvento.objects.filter(evaluador=evaluador)

    return render(request, 'usuarios/inicio_evaluador.html', {
        'usuario': request.user,
        'evaluador_eventos': evaluador_eventos,
    })

@login_required
def inicio_asistente(request):
    usuario = request.user
    if usuario.rol != 'asistente':
        messages.error(request, "No tienes permisos para ver esta página.")
        return redirect('/usuarios/login/')
    inscripciones = InscripcionEvento.objects.filter(usuario=usuario)
    return render(request, 'usuarios/mis_inscripciones.html', {
        'inscripciones': inscripciones
    })

# ----------- Vistas de administración de eventos -----------

@login_required
def eventos_cancelacion_admin(request):
    if request.user.rol != 'admin':
        messages.error(request, "No tienes permisos para ver esta página.")
        return redirect('/usuarios/login/')
    eventos = Evento.objects.all()
    return render(request, 'usuarios/eventos_cancelacion_admin.html', {'eventos': eventos})

@login_required
def cancelar_evento(request, evento_id):
    if request.user.rol != 'admin':
        messages.error(request, "No tienes permisos para cancelar eventos.")
        return redirect('eventos_cancelacion_admin')
    evento = get_object_or_404(Evento, id=evento_id)
    if request.method == 'POST':
        evento.delete()
        messages.success(request, f"El evento '{evento.nombre}' ha sido eliminado.")
    return redirect('eventos_cancelacion_admin')

@login_required
def eventos_programacion_admin(request):
    if request.user.rol != 'admin':
        messages.error(request, "No tienes permisos para ver esta página.")
        return redirect('/usuarios/login/')
    eventos = Evento.objects.all()
    return render(request, 'usuarios/eventos_programacion_admin.html', {'eventos': eventos})

@login_required
def cargar_programacion_evento(request, evento_id):
    if request.user.rol != 'admin':
        messages.error(request, "No tienes permisos para esta acción.")
        return redirect('eventos_programacion_admin')
    evento = get_object_or_404(Evento, id=evento_id)
    if request.method == 'POST':
        form = ProgramacionEventoForm(request.POST)
        if form.is_valid():
            programacion = form.save(commit=False)
            programacion.evento = evento
            programacion.save()
            messages.success(request, "Programación cargada correctamente.")
            return redirect('eventos_programacion_admin')
    else:
        form = ProgramacionEventoForm()
    return render(request, 'usuarios/cargar_programacion_evento.html', {'form': form, 'evento': evento})

# ----------- Vistas de gestión de inscripciones (admin) -----------

@login_required
def participantes_preinscritos_admin(request, evento_id):
    if request.user.rol != 'admin':
        messages.error(request, "No tienes permisos para ver esta página.")
        return redirect('/usuarios/login/')
    inscripciones = InscripcionEvento.objects.filter(evento_id=evento_id, usuario__rol='participante')
    datos = []
    for inscripcion in inscripciones:
        documentos = DocumentoParticipante.objects.filter(inscripcion=inscripcion)
        datos.append({'inscripcion': inscripcion, 'documentos': documentos})
    return render(request, 'usuarios/participantes_preinscritos_admin.html', {'datos': datos})

@login_required
def evaluadores_preinscritos_admin(request, evento_id):
    if request.user.rol != 'admin':
        messages.error(request, "No tienes permisos para ver esta página.")
        return redirect('/usuarios/login/')
    from eventos.models import EvaluadorEvento, Evento
    evento = get_object_or_404(Evento, id=evento_id)
    evaluadores_evento = evento.evaluadores_asignados.all()
    datos = []
    from inscripciones.models import InscripcionEvento
    from documentos.models import DocumentoParticipante
    for rel in evaluadores_evento:
        inscripcion = InscripcionEvento.objects.filter(usuario=rel.evaluador.usuario, evento=evento).first()
        documentos = DocumentoParticipante.objects.filter(inscripcion=inscripcion) if inscripcion else []
        datos.append({'rel': rel, 'inscripcion': inscripcion, 'documentos': documentos})
    return render(request, 'usuarios/evaluadores_preinscritos_admin.html', {
        'evento': evento,
        'datos': datos
    })

@login_required
def aprobar_inscripcion_participante(request, inscripcion_id, nuevo_estado):
    if request.user.rol != 'admin':
        messages.error(request, "No tienes permisos para esta acción.")
        return redirect('/usuarios/login/')
    inscripcion = get_object_or_404(InscripcionEvento, id=inscripcion_id, usuario__rol='participante')
    inscripcion.estado = nuevo_estado
    clave_generada = None
    if nuevo_estado == 'admitido':
        # Generar clave aleatoria y asignar al usuario
        clave_generada = secrets.token_urlsafe(8)
        usuario = inscripcion.usuario
        usuario.set_password(clave_generada)
        usuario.save()
        # Si quieres guardar la clave en la inscripción, descomenta:
        # inscripcion.clave_acceso = clave_generada
    inscripcion.save()
    evento = inscripcion.evento
    if nuevo_estado == 'admitido' and clave_generada:
        mensaje = f"¡Preinscripción exitosa!\nEvento: {evento.nombre}\n\nTu clave de acceso es: {clave_generada}\n\nGuárdala en un lugar seguro."
        return render(request, 'usuarios/preinscripcion_exitosa.html', {'evento': evento, 'mensaje': mensaje})
    else:
        messages.success(request, f"Inscripción actualizada a '{nuevo_estado}'.")
        return redirect('participantes_preinscritos_admin', evento_id=evento.id)

@login_required
def eventos_para_aprobar_participantes(request):
    if request.user.rol != 'admin':
        messages.error(request, "No tienes permisos para ver esta página.")
        return redirect('/usuarios/login/')
    eventos = Evento.objects.all()
    return render(request, 'usuarios/eventos_para_aprobar_participantes.html', {'eventos': eventos})

@login_required
def lista_eventos_cambiar_participante(request):
    if request.user.rol != 'admin':
        messages.error(request, "No tienes permisos para ver esta página.")
        return redirect('/usuarios/login/')
    eventos = Evento.objects.all()
    return render(request, 'usuarios/lista-eventos-cambiar-participante.html', {'eventos': eventos})

@login_required
def asistentes_inscritos_todos_eventos(request):
    if request.user.rol != 'admin':
        messages.error(request, "No tienes permisos para ver esta página.")
        return redirect('/usuarios/login/')
    eventos = Evento.objects.all()
    datos = []
    for evento in eventos:
        inscripciones = InscripcionEvento.objects.filter(evento=evento, usuario__rol='asistente')
        datos.append({'evento': evento, 'inscripciones': inscripciones})
    return render(request, 'usuarios/asistentes_inscritos_todos_eventos.html', {'datos': datos})

@login_required
def lista_eventos_cambiar_estado(request):
    if request.user.rol != 'admin':
        messages.error(request, "No tienes permisos para esta acción.")
        return redirect('inicio_admin')
    eventos = Evento.objects.all()
    return render(request, 'usuarios/eventos_asistente_estado.html', {'eventos': eventos})

@login_required
def cambiar_estado_asistente(request, evento_id):
    if request.user.rol != 'admin':
        messages.error(request, "No tienes permisos para esta acción.")
        return redirect('inicio_admin')
    evento = get_object_or_404(Evento, id=evento_id)
    evento.inscripciones_habilitadas = not evento.inscripciones_habilitadas
    evento.save()
    estado = "habilitadas" if evento.inscripciones_habilitadas else "deshabilitadas"
    return render(request, 'usuarios/cambiar_estado_asistente.html', {'evento': evento, 'estado': estado})

@login_required
def asistentes_inscritos_evento(request, evento_id):
    if request.user.rol != 'admin':
        messages.error(request, "No tienes permisos para esta acción.")
        return redirect('inicio_admin')
    evento = get_object_or_404(Evento, id=evento_id)
    inscripciones = InscripcionEvento.objects.filter(evento=evento)
    return render(request, 'usuarios/cambiar_estado_asistente.html', {'evento': evento, 'inscripciones': inscripciones})

@login_required
def cambiar_estado_asistente_evento(request, inscripcion_id, nuevo_estado):
    if request.user.rol != 'admin':
        messages.error(request, "No tienes permisos para esta acción.")
        return redirect('inicio_admin')
    inscripcion = get_object_or_404(InscripcionEvento, id=inscripcion_id)
    inscripcion.estado = nuevo_estado
    inscripcion.save()
    return redirect('asistentes_inscritos_evento', evento_id=inscripcion.evento.id)

@login_required
def estadisticas_asistentes_evento(request):
    if request.user.rol != 'admin':
        messages.error(request, "No tienes permisos para ver esta página.")
        return redirect('/usuarios/login/')
    eventos = Evento.objects.all()
    estadisticas = []
    for evento in eventos:
        total_asistentes = InscripcionEvento.objects.filter(evento=evento, usuario__rol='asistente').count()
        admitidos = InscripcionEvento.objects.filter(evento=evento, usuario__rol='asistente', estado='admitido').count()
        rechazados = InscripcionEvento.objects.filter(evento=evento, usuario__rol='asistente', estado='rechazado').count()
        estadisticas.append({
            'evento': evento,
            'total': total_asistentes,
            'admitidos': admitidos,
            'rechazados': rechazados,
        })
    return render(request, 'usuarios/estadisticas_asistentes_evento.html', {'estadisticas': estadisticas})

@login_required
def ver_evaluaciones_evento(request, evento_id):
    usuario = request.user
    participante = getattr(usuario, 'participante', None)
    if not participante:
        return redirect('mis_inscripciones')
    proyectos = Proyecto.objects.filter(participante=participante, evento_id=evento_id)
    evaluaciones = Evaluacion.objects.filter(proyecto__in=proyectos)
    evento = get_object_or_404(Evento, id=evento_id)
    return render(request, 'usuarios/ver_evaluaciones_evento.html', {
        'evento': evento,
        'proyectos': proyectos,
        'evaluaciones': evaluaciones
    })

@login_required
def eventos_gestion_instrumentos_admin(request):
    if not request.user.is_authenticated or request.user.rol != 'admin':
        from django.contrib import messages
        messages.error(request, "No tienes permisos para esta acción.")
        return redirect('/usuarios/login/')
    # Mostrar solo los eventos donde el usuario es admin (ajusta si tienes relación directa)
    eventos = Evento.objects.all()  # Filtra si hay relación admin-evento
    return render(request, 'usuarios/eventos_gestion_instrumentos_admin.html', {'eventos': eventos})


@login_required
def editar_info_evaluador(request, evento_id):
    usuario = request.user
    evento = get_object_or_404(Evento, id=evento_id)
    inscripcion = InscripcionEvento.objects.filter(usuario=usuario, evento=evento).first()
    documento = DocumentoParticipante.objects.filter(inscripcion=inscripcion).first()
    if request.method == 'POST':
        form = PreinscripcionEvaluadorForm(request.POST, request.FILES, initial={
            'nombre': usuario.first_name,
            'correo': usuario.email,
        })
        if form.is_valid():
            usuario.first_name = form.cleaned_data['nombre']
            usuario.email = form.cleaned_data['correo']
            usuario.save()
            nuevo_doc = form.cleaned_data.get('documento')
            if nuevo_doc:
                if documento:
                    documento.archivo = nuevo_doc
                    documento.save()
                else:
                    DocumentoParticipante.objects.create(
                        inscripcion=inscripcion,
                        archivo=nuevo_doc,
                        descripcion="Documento de preinscripción evaluador"
                    )
            return redirect('perfil_participante')
    else:
        form = PreinscripcionEvaluadorForm(initial={
            'nombre': usuario.first_name,
            'correo': usuario.email,
        })
    return render(request, 'usuarios/editar_info_evaluador.html', {
        'form': form,
        'documento': documento,
        'evento': evento
    })


@login_required
def descargar_comprobante_evaluador(request, evento_id):
    usuario = request.user
    try:
        evaluador = usuario.evaluador
    except Exception:
        return HttpResponse("No eres evaluador.", status=403)
    ev_evento = EvaluadorEvento.objects.filter(evaluador=evaluador, evento_id=evento_id, estado='admitido').first()
    if not ev_evento:
        return HttpResponse("No tienes permiso para descargar el comprobante.", status=403)
    buffer = BytesIO()
    p = canvas.Canvas(buffer)
    p.setFont("Helvetica", 14)
    p.drawString(100, 810, f"Comprobante de inscripción como Evaluador")
    p.setFont("Helvetica", 12)
    p.drawString(100, 790, f"Evento: {ev_evento.evento.nombre}")
    p.drawString(100, 770, f"Fecha de inicio: {ev_evento.evento.fecha_inicio}")
    p.drawString(100, 750, f"Fecha de finalización: {ev_evento.evento.fecha_fin}")
    p.drawString(100, 730, f"Evaluador: {usuario.first_name} {usuario.last_name} ({usuario.email})")
    qr_data = f"Evento: {ev_evento.evento.nombre} | Evaluador: {usuario.first_name} {usuario.last_name} | Email: {usuario.email} | Estado: {ev_evento.estado}"
    qr_img = qrcode.make(qr_data)
    qr_buffer = BytesIO()
    qr_img.save(qr_buffer, format='PNG')
    qr_buffer.seek(0)
    qr_pil = Image.open(qr_buffer)
    p.drawInlineImage(qr_pil, 100, 600, 100, 100)
    p.showPage()
    p.save()
    buffer.seek(0)
    return HttpResponse(buffer, content_type='application/pdf')


@login_required
def detalle_evento_evaluador(request, evento_id):
    usuario = request.user
    try:
        evaluador = usuario.evaluador
    except Exception:
        return HttpResponse("No eres evaluador.", status=403)
    # Solo permitir si es evaluador de ese evento
    if not EvaluadorEvento.objects.filter(evaluador=evaluador, evento_id=evento_id).exists():
        return HttpResponse("No tienes permiso para ver este evento.", status=403)
    evento = Evento.objects.get(id=evento_id)
    return render(request, 'usuarios/detalle_evento_evaluador.html', {'evento': evento})

@login_required
def ver_info_tecnica_participante(request, evento_id):
    evento = Evento.objects.get(id=evento_id)
    info_tecnica = InfoTecnicaEvento.objects.filter(evento=evento)
    return render(request, 'eventos/ver_info_tecnica_participante.html', {
        'evento': evento,
        'info_tecnica': info_tecnica
    })




def sin_permiso(request):
    return render(request, 'usuarios/sin_permiso.html')

@login_required
def aprobar_inscripcion_evaluador(request, evaluador_evento_id, nuevo_estado):
    if request.user.rol != 'admin':
        from django.contrib import messages
        messages.error(request, "No tienes permisos para esta acción.")
        return redirect('login')
    from eventos.models import EvaluadorEvento
    evaluador_evento = get_object_or_404(EvaluadorEvento, id=evaluador_evento_id)
    usuario = evaluador_evento.evaluador.usuario
    # Generar clave dinámica si es admitido
    clave_generada = None
    if request.method == 'POST':
        evaluador_evento.estado = nuevo_estado
        evaluador_evento.save()
        if nuevo_estado == 'admitido':
            import secrets
            clave_generada = secrets.token_urlsafe(8)
            usuario.set_password(clave_generada)
            usuario.save()
        # Enviar correo
        from django.core.mail import send_mail
        asunto = f"Resultado de preinscripción como evaluador en el evento {evaluador_evento.evento.nombre}"
        if nuevo_estado == 'admitido':
            mensaje = f"¡Felicidades! Has sido admitido como evaluador en el evento '{evaluador_evento.evento.nombre}'.\n\nTu clave de acceso es: {clave_generada}\n\nPuedes acceder al panel de evaluador con tu correo y esta clave."
        else:
            mensaje = f"Lamentamos informarte que no has sido admitido como evaluador en el evento '{evaluador_evento.evento.nombre}'."
        send_mail(
            asunto,
            mensaje,
            None,
            [usuario.email],
            fail_silently=False
        )
        from django.contrib import messages
        messages.success(request, f"Evaluador actualizado a '{nuevo_estado}'. Se ha enviado un correo a {usuario.email}.")
    return redirect('lista_eventos_evaluadores')

@login_required
def crear_inscripcion_evaluador(request, evento_id):
    usuario = request.user
    evento = get_object_or_404(Evento, id=evento_id)
    usuario.rol = 'evaluador'
    usuario.save()
    # Crear Evaluador si no existe
    evaluador, _ = Evaluador.objects.get_or_create(usuario=usuario)
    # Crear relación EvaluadorEvento si no existe
    from eventos.models import EvaluadorEvento
    EvaluadorEvento.objects.get_or_create(evaluador=evaluador, evento=evento, defaults={'estado': 'pendiente'})
    return redirect('editar_info_evaluador', evento_id=evento.id)
@login_required
def admin_certificados_evento(request, evento_id):
    from proyectos.models import Proyecto
    from usuarios.models import Participante
    from eventos.models import Evento
    evento = get_object_or_404(Evento, id=evento_id)
    participantes = Participante.objects.filter(proyecto__evento=evento).distinct()
    enviados = False
    if request.method == 'POST':
        for participante in participantes:
            if request.POST.get(f'seleccionado_{participante.id}'):
                puesto = request.POST.get(f'puesto_{participante.id}')
                if puesto:
                    from eventos.views import enviar_certificado_reconocimiento
                    enviar_certificado_reconocimiento(participante, evento, puesto)
        enviados = True
    return render(request, 'usuarios/admin_certificados_evento.html', {
        'participantes': participantes,
        'evento_id': evento_id,
        'enviados': enviados
    })

import os
from django.http import HttpResponse
from django.conf import settings
from PIL import Image, ImageDraw, ImageFont
from eventos.models import Evento

def descargar_imagen(request, evento_id):
    # Obtener datos del evento desde la base de datos
    evento = Evento.objects.get(id=evento_id)

    # Ruta de la plantilla
    plantilla_path = os.path.join(settings.BASE_DIR, 'eventos/static/images/plantilla.png')

    # Abrir la imagen
    imagen = Image.open(plantilla_path)

    # Crear un objeto para dibujar en la imagen
    draw = ImageDraw.Draw(imagen)

    # Ruta de las fuentes
    font_title_path = os.path.join(settings.BASE_DIR, 'eventos/static/fonts/Roboto-Bold.ttf')
    font_text_path = os.path.join(settings.BASE_DIR, 'eventos/static/fonts/Roboto-Regular.ttf')

    # Fuentes con tamaños diferentes
    font_title = ImageFont.truetype(font_title_path, size=80)  # Fuente más grande para el título
    font_text = ImageFont.truetype(font_text_path, size=30)    # Fuente más pequeña para el texto

    # Dibujar el título (nombre del evento) con ajuste de texto largo
    titulo = evento.nombre
    max_width_title = 1200  # Máximo ancho permitido para el título
    y_position_title = 300  # Posición inicial en el eje Y para el título
    for line in wrap_text(titulo, font_title, max_width_title):
        draw.text((50, y_position_title), line, fill="black", font=font_title)
        y_position_title += 90  # Incrementar la posición Y para la siguiente línea

    # Dibujar la descripción con ajuste de texto largo
    descripcion = evento.descripcion
    max_width = 1100  # Máximo ancho permitido para la descripción
    y_position = y_position_title + 50  # Posición inicial en el eje Y para la descripción
    for line in wrap_text(descripcion, font_text, max_width):
        draw.text((50, y_position), line, fill="black", font=font_text)
        y_position += 40  # Incrementar la posición Y para la siguiente línea

    # Dibujar la fecha y lugar con fuente más pequeña
    draw.text((240, 1290), f"Fecha: {evento.fecha_inicio} - {evento.fecha_fin}", fill="black", font=font_text)
    draw.text((240, 1380), f"Lugar: {evento.lugar}", fill="black", font=font_text)

    # Guardar la imagen en memoria
    response = HttpResponse(content_type="image/png")
    response['Content-Disposition'] = f'attachment; filename="Evento Eventsoft {evento.nombre}.png"'  # Configurar para descarga automática
    imagen.save(response, "PNG")
    return response

def wrap_text(text, font, max_width):
    """
    Divide el texto en líneas para que no exceda el ancho máximo.
    """
    words = text.split(' ')
    lines = []
    current_line = ""

    for word in words:
        test_line = f"{current_line} {word}".strip()
        width, _ = font.getbbox(test_line)[2:]  # Usar getbbox para calcular el ancho del texto
        if width <= max_width:
            current_line = test_line
        else:
            lines.append(current_line)
            current_line = word

    if current_line:
        lines.append(current_line)

    return lines