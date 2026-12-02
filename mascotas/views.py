from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth import update_session_auth_hash
from django.db import transaction, IntegrityError
from django.db.models import Count, Q
from django.core.exceptions import PermissionDenied
from django.views.decorators.http import require_POST
from django.utils.http import url_has_allowed_host_and_scheme

from .models import (
    Mascota,
    Resena,
    SolicitudAdopcion,
    MensajeChat,
    Favorito
)

from .forms import (
    RegistroUsuarioForm,
    ResenaForm,
    MascotaForm,
    SolicitudAdopcionForm,
    EditarPerfilForm
)


# ==========================================
# FUNCIONES AUXILIARES
# ==========================================

def es_administrador(usuario):

    return usuario.is_authenticated and (
        usuario.is_staff or usuario.is_superuser
    )


def comprobar_administrador(request):

    if not request.user.is_superuser:

        raise PermissionDenied(
            'No tienes permiso para realizar esta acción.'
        )


def obtener_favoritos(request):

    if request.user.is_authenticated:

        return list(
            Favorito.objects.filter(
                usuario=request.user
            ).values_list(
                'mascota_id',
                flat=True
            )
        )

    return []


# ==========================================
# PÁGINA DE INICIO
# ==========================================

def inicio(request):

    mascotas = Mascota.objects.filter(
        disponible=True
    ).order_by('-fecha_registro')[:6]

    resenas = Resena.objects.select_related(
        'usuario'
    ).order_by('-fecha')[:6]

    contexto = {

        'mascotas': mascotas,

        'resenas': resenas,

        'favoritos_ids': obtener_favoritos(request),

        'total_mascotas': Mascota.objects.count(),

        'mascotas_disponibles': Mascota.objects.filter(
            disponible=True
        ).count(),

        'total_adopciones': SolicitudAdopcion.objects.filter(
            estado='Aprobada'
        ).count(),

        'total_usuarios': User.objects.filter(
            is_staff=False,
            is_superuser=False
        ).count(),

        'total_resenas': Resena.objects.count(),

        'especies': Mascota._meta.get_field(
            'especie'
        ).choices,

        'tamanos': Mascota._meta.get_field(
            'tamano'
        ).choices,

        'sexos': Mascota._meta.get_field(
            'sexo'
        ).choices,

    }

    return render(
        request,
        'mascotas/inicio.html',
        contexto
    )


# ==========================================
# CATÁLOGO PROFESIONAL CON FILTROS
# ==========================================

def catalogo(request):

    mascotas = Mascota.objects.filter(
        disponible=True
    )

    busqueda = request.GET.get(
        'buscar',
        request.GET.get('q', '')
    ).strip()[:100]

    especie = request.GET.get(
        'especie', ''
    ).strip()

    tamano = request.GET.get(
        'tamano', ''
    ).strip()

    edad = request.GET.get(
        'edad', ''
    ).strip().lower()

    sexo = request.GET.get(
        'sexo', ''
    ).strip()

    orden = request.GET.get(
        'orden', 'recientes'
    )

    # BUSCADOR POR NOMBRE, RAZA Y DESCRIPCIÓN

    if busqueda:

        mascotas = mascotas.filter(

            Q(nombre__icontains=busqueda)

            | Q(raza__icontains=busqueda)

            | Q(descripcion__icontains=busqueda)

        )

    # FILTRO POR ESPECIE

    if especie.lower() in ('otras', 'otros'):
        mascotas = mascotas.exclude(
            Q(especie__iexact='perro') |
            Q(especie__iexact='gato')
        )

    elif especie.lower() not in ('', 'todos', 'todas'):
        mascotas = mascotas.filter(
            especie__iexact=especie
        )

    # FILTRO POR TAMAÑO

    if tamano.lower() not in ('', 'todos', 'todas'):

        mascotas = mascotas.filter(
            tamano__iexact=tamano
        )

    # FILTRO POR SEXO

    if sexo.lower() not in ('', 'todos', 'todas'):

        mascotas = mascotas.filter(
            sexo__iexact=sexo
        )

    # FILTRO POR EDAD EN MESES

    if edad in ('cachorro', 'cachorros'):

        mascotas = mascotas.filter(
            edad__lt=12
        )

    elif edad in ('joven', 'jovenes', 'jóvenes'):

        mascotas = mascotas.filter(
            edad__gte=12,
            edad__lt=36
        )

    elif edad in ('adulto', 'adultos'):

        mascotas = mascotas.filter(
            edad__gte=36,
            edad__lt=96
        )

    elif edad in ('senior', 'mayor', 'mayores'):

        mascotas = mascotas.filter(
            edad__gte=96
        )

    # FILTROS DE SALUD

    if request.GET.get('vacunado') == '1':

        mascotas = mascotas.filter(
            vacunado=True
        )

    if request.GET.get('esterilizado') == '1':

        mascotas = mascotas.filter(
            esterilizado=True
        )

    # ORDENAMIENTO

    if orden == 'menor_edad':

        mascotas = mascotas.order_by(
            'edad', 'id'
        )

    elif orden == 'mayor_edad':

        mascotas = mascotas.order_by(
            '-edad', 'id'
        )

    elif orden == 'nombre':

        mascotas = mascotas.order_by(
            'nombre', 'id'
        )

    else:

        mascotas = mascotas.order_by(
            '-fecha_registro', '-id'
        )

    contexto = {

        'mascotas': mascotas,

        'total_resultados': mascotas.count(),

        'favoritos_ids': obtener_favoritos(request),

        'busqueda': busqueda,

        'especie_seleccionada': especie,

        'tamano_seleccionado': tamano,

        'edad_seleccionada': edad,

        'sexo_seleccionado': sexo,

        'orden_seleccionado': orden,

        'vacunado_seleccionado': (
            request.GET.get('vacunado') == '1'
        ),

        'esterilizado_seleccionado': (
            request.GET.get('esterilizado') == '1'
        ),

        'especies': Mascota._meta.get_field(
            'especie'
        ).choices,

        'tamanos': Mascota._meta.get_field(
            'tamano'
        ).choices,

        'sexos': Mascota._meta.get_field(
            'sexo'
        ).choices,

    }

    return render(
        request,
        'mascotas/catalogo.html',
        contexto
    )


# ==========================================
# DETALLE DE MASCOTA
# ==========================================

def detalle_mascota(request, mascota_id):

    if (
        request.user.is_authenticated
        and request.user.is_superuser
    ):

        mascota = get_object_or_404(
            Mascota,
            pk=mascota_id
        )

    else:

        mascota = get_object_or_404(
            Mascota,
            pk=mascota_id,
            disponible=True
        )

    es_favorito = False

    solicitud_existente = None

    if request.user.is_authenticated:

        es_favorito = Favorito.objects.filter(
            usuario=request.user,
            mascota=mascota
        ).exists()

        solicitud_existente = SolicitudAdopcion.objects.filter(
            usuario=request.user,
            mascota=mascota
        ).first()

    mascotas_relacionadas = Mascota.objects.filter(
        especie=mascota.especie,
        disponible=True
    ).exclude(
        pk=mascota.pk
    ).order_by('-fecha_registro')[:3]

    contexto = {

        'mascota': mascota,

        'es_favorito': es_favorito,

        'favoritos_ids': obtener_favoritos(request),

        'solicitud_existente': solicitud_existente,

        'mascotas_relacionadas': mascotas_relacionadas,

        'formulario_adopcion': SolicitudAdopcionForm(),

    }

    return render(
        request,
        'mascotas/detalle_mascota.html',
        contexto
    )


# ==========================================
# AGREGAR O QUITAR FAVORITOS
# ==========================================

@login_required(login_url='login')
@require_POST
def cambiar_favorito(request, mascota_id):

    if es_administrador(request.user):

        messages.error(
            request,
            'Los administradores no pueden guardar favoritos.'
        )

        return redirect('catalogo')

    mascota = get_object_or_404(
        Mascota,
        pk=mascota_id
    )

    with transaction.atomic():

        favorito = Favorito.objects.filter(
            usuario=request.user,
            mascota=mascota
        ).first()

        if favorito:

            favorito.delete()

            messages.success(
                request,
                f'{mascota.nombre} fue eliminado de tus favoritos.'
            )

        elif mascota.disponible:

            Favorito.objects.get_or_create(
                usuario=request.user,
                mascota=mascota
            )

            messages.success(
                request,
                f'¡{mascota.nombre} fue agregado a tus favoritos!'
            )

        else:

            messages.warning(
                request,
                'Esta mascota ya no está disponible.'
            )

    siguiente = request.POST.get('next', '')

    if siguiente and url_has_allowed_host_and_scheme(
        url=siguiente,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure()
    ):

        return redirect(siguiente)

    return redirect('catalogo')


# ==========================================
# PÁGINA DE ADOPCIONES
# ==========================================

def adopciones(request):

    mascotas = Mascota.objects.filter(
        disponible=True
    ).order_by('-fecha_registro')[:3]

    solicitudes = []

    if (
        request.user.is_authenticated
        and not es_administrador(request.user)
    ):

        solicitudes = SolicitudAdopcion.objects.filter(
            usuario=request.user
        ).select_related(
            'mascota'
        ).order_by('-fecha')

    contexto = {

        'mascotas': mascotas,

        'solicitudes': solicitudes,

        'total_adopciones': SolicitudAdopcion.objects.filter(
            estado='Aprobada'
        ).count(),

    }

    return render(
        request,
        'mascotas/adopciones.html',
        contexto
    )


# ==========================================
# REGISTRO DE USUARIOS
# ==========================================

def registro(request):

    if request.user.is_authenticated:

        return redirect('inicio')

    if request.method == 'POST':

        formulario = RegistroUsuarioForm(
            request.POST
        )

        if formulario.is_valid():

            usuario = formulario.save()

            login(request, usuario)

            messages.success(
                request,
                '¡Bienvenido a Huellitas de Amor!'
            )

            return redirect('inicio')

    else:

        formulario = RegistroUsuarioForm()

    return render(
        request,
        'mascotas/registro.html',
        {
            'formulario': formulario
        }
    )


# ==========================================
# INICIAR SESIÓN
# ==========================================

def iniciar_sesion(request):

    if request.user.is_authenticated:

        return redirect('inicio')

    siguiente = request.POST.get(
        'next',
        request.GET.get('next', '')
    )

    if request.method == 'POST':

        username = request.POST.get(
            'username', ''
        ).strip()

        password = request.POST.get(
            'password', ''
        )

        usuario = authenticate(
            request,
            username=username,
            password=password
        )

        if usuario is not None:

            login(request, usuario)

            messages.success(
                request,
                '¡Bienvenido nuevamente a Huellitas de Amor!'
            )

            if siguiente and url_has_allowed_host_and_scheme(
                url=siguiente,
                allowed_hosts={request.get_host()},
                require_https=request.is_secure()
            ):

                return redirect(siguiente)

            return redirect('inicio')

        messages.error(
            request,
            'El usuario o la contraseña son incorrectos.'
        )

    return render(
        request,
        'mascotas/login.html',
        {
            'next': siguiente
        }
    )


# ==========================================
# CERRAR SESIÓN
# ==========================================

def cerrar_sesion(request):

    if request.method == 'POST':

        logout(request)

        messages.success(
            request,
            'Has cerrado sesión correctamente.'
        )

    return redirect('inicio')


# ==========================================
# PERFIL DEL USUARIO
# ==========================================

@login_required(login_url='login')
def perfil(request):

    if es_administrador(request.user):

        return redirect('admin:index')

    solicitudes = SolicitudAdopcion.objects.filter(
        usuario=request.user
    ).select_related(
        'mascota'
    ).order_by('-fecha')

    resenas = Resena.objects.filter(
        usuario=request.user
    ).order_by('-fecha')

    favoritos = Favorito.objects.filter(
        usuario=request.user
    ).select_related(
        'mascota'
    ).order_by('-id')

    contexto = {

        'solicitudes': solicitudes,

        'resenas': resenas,

        'favoritos': favoritos,

        'total_favoritos': favoritos.count(),

        'total_solicitudes': solicitudes.count(),

        'solicitudes_pendientes': solicitudes.filter(
            estado='Pendiente'
        ).count(),

        'solicitudes_aprobadas': solicitudes.filter(
            estado='Aprobada'
        ).count(),

        'mensajes_no_leidos': MensajeChat.objects.filter(
            usuario=request.user,
            remitente='administrador',
            leido=False
        ).count(),

    }

    return render(
        request,
        'mascotas/perfil.html',
        contexto
    )


# ==========================================
# SOLICITAR ADOPCIÓN
# ==========================================

@login_required(login_url='login')
def solicitar_adopcion(request, mascota_id):

    if es_administrador(request.user):

        messages.error(
            request,
            'Los administradores no pueden solicitar adopciones.'
        )

        return redirect('catalogo')

    if request.method != 'POST':

        return redirect(
            'detalle_mascota',
            mascota_id=mascota_id
        )

    formulario = SolicitudAdopcionForm(
        request.POST
    )

    if not formulario.is_valid():

        for errores in formulario.errors.values():

            for error in errores:

                messages.error(request, error)

        return redirect(
            'detalle_mascota',
            mascota_id=mascota_id
        )

    try:

        with transaction.atomic():

            mascota = get_object_or_404(
                Mascota.objects.select_for_update(),
                pk=mascota_id
            )

            if not mascota.disponible:

                messages.error(
                    request,
                    'Esta mascota ya no está disponible.'
                )

                return redirect('catalogo')

            if SolicitudAdopcion.objects.filter(
                usuario=request.user,
                mascota=mascota
            ).exists():

                messages.warning(
                    request,
                    'Ya tienes una solicitud para esta mascota.'
                )

                return redirect('perfil')

            solicitud = formulario.save(
                commit=False
            )

            solicitud.usuario = request.user

            solicitud.mascota = mascota

            solicitud.estado = 'Pendiente'

            solicitud.save()

    except IntegrityError:

        messages.error(
            request,
            'No se pudo registrar la solicitud.'
        )

        return redirect('perfil')

    messages.success(
        request,
        f'¡Tu solicitud para adoptar a {mascota.nombre} '
        'se envió correctamente!'
    )

    return redirect('perfil')




# ==========================================
# PÁGINA PÚBLICA DE RESEÑAS
# ==========================================

def ver_resenas(request):

    resenas = Resena.objects.select_related(
        'usuario'
    ).order_by('-fecha')

    return render(
        request,
        'mascotas/resenas.html',
        {
            'resenas': resenas,
            'total_resenas': resenas.count()
        }
    )


# ==========================================
# CREAR RESEÑA
# ==========================================

@login_required(login_url='login')
def crear_resena(request):

    if es_administrador(request.user):

        messages.error(
            request,
            'Los administradores no pueden publicar reseñas.'
        )

        return redirect('inicio')

    if request.method == 'POST':

        formulario = ResenaForm(
            request.POST
        )

        if formulario.is_valid():

            resena = formulario.save(
                commit=False
            )

            resena.usuario = request.user

            resena.save()

            messages.success(
                request,
                '¡Tu reseña fue publicada correctamente!'
            )

            return redirect('perfil')

    else:

        formulario = ResenaForm()

    return render(
        request,
        'mascotas/crear_resena.html',
        {
            'formulario': formulario
        }
    )


# ==========================================
# EDITAR RESEÑA
# ==========================================

@login_required(login_url='login')
def editar_resena(request, resena_id):

    resena = get_object_or_404(
        Resena,
        pk=resena_id
    )

    administrador = es_administrador(
        request.user
    )

    propietario = (
        resena.usuario_id == request.user.id
    )

    if not administrador and not propietario:

        raise PermissionDenied(
            'No tienes permiso para editar esta reseña.'
        )

    if request.method == 'POST':

        formulario = ResenaForm(
            request.POST,
            instance=resena
        )

        if formulario.is_valid():

            formulario.save()

            messages.success(
                request,
                '¡La reseña fue actualizada correctamente!'
            )

            if request.user.is_superuser:

                return redirect('gestionar_resenas')

            if administrador:

                return redirect('ver_resenas')

            return redirect('perfil')

    else:

        formulario = ResenaForm(
            instance=resena
        )

    return render(
        request,
        'mascotas/editar_resena.html',
        {
            'formulario': formulario,
            'resena': resena
        }
    )


# ==========================================
# ELIMINAR RESEÑA
# ==========================================

@login_required(login_url='login')
def eliminar_resena(request, resena_id):

    resena = get_object_or_404(
        Resena,
        pk=resena_id
    )

    administrador = es_administrador(
        request.user
    )

    propietario = (
        resena.usuario_id == request.user.id
    )

    if not administrador and not propietario:

        raise PermissionDenied(
            'No tienes permiso para eliminar esta reseña.'
        )

    if request.method == 'POST':

        resena.delete()

        messages.success(
            request,
            'La reseña fue eliminada correctamente.'
        )

        if request.user.is_superuser:

            return redirect('gestionar_resenas')

        if administrador:

            return redirect('inicio')

        return redirect('perfil')

    return render(
        request,
        'mascotas/eliminar_resena.html',
        {
            'resena': resena
        }
    )


# ==========================================
# PANEL ADMINISTRATIVO PRINCIPAL
# ==========================================

@login_required(login_url='login')
def panel_administrador(request):

    comprobar_administrador(request)

    contexto = {

        'total_mascotas': Mascota.objects.count(),

        'mascotas_disponibles': Mascota.objects.filter(
            disponible=True
        ).count(),

        'mascotas_no_disponibles': Mascota.objects.filter(
            disponible=False
        ).count(),

        'total_usuarios': User.objects.filter(
            is_staff=False,
            is_superuser=False
        ).count(),

        'total_resenas': Resena.objects.count(),

        'solicitudes_pendientes': SolicitudAdopcion.objects.filter(
            estado='Pendiente'
        ).count(),

        'solicitudes_aprobadas': SolicitudAdopcion.objects.filter(
            estado='Aprobada'
        ).count(),

        'solicitudes_rechazadas': SolicitudAdopcion.objects.filter(
            estado='Rechazada'
        ).count(),

        'total_favoritos': Favorito.objects.count(),

        'mensajes_pendientes': MensajeChat.objects.filter(
            remitente='usuario',
            leido=False,
            usuario__is_staff=False,
            usuario__is_superuser=False
        ).count(),

        'ultimas_mascotas': Mascota.objects.order_by(
            '-fecha_registro'
        )[:5],

        'ultimas_solicitudes': SolicitudAdopcion.objects.select_related(
            'usuario',
            'mascota'
        ).order_by('-fecha')[:5],

    }

    return render(
        request,
        'mascotas/panel_administrador.html',
        contexto
    )


# ==========================================
# AGREGAR MASCOTA
# ==========================================

@login_required(login_url='login')
def agregar_mascota(request):

    comprobar_administrador(request)

    if request.method == 'POST':

        formulario = MascotaForm(
            request.POST,
            request.FILES
        )

        if formulario.is_valid():

            mascota = formulario.save()

            messages.success(
                request,
                f'¡{mascota.nombre} fue registrada correctamente!'
            )

            return redirect('catalogo')

    else:

        formulario = MascotaForm()

    return render(
        request,
        'mascotas/admin_agregar_mascota.html',
        {
            'formulario': formulario
        }
    )


# ==========================================
# GESTIONAR MASCOTAS
# ==========================================

@login_required(login_url='login')
def gestionar_mascotas(request):

    comprobar_administrador(request)

    mascotas = Mascota.objects.all().order_by(
        '-fecha_registro'
    )

    contexto = {

        'mascotas': mascotas,

        'total_mascotas': Mascota.objects.count(),

        'mascotas_disponibles': Mascota.objects.filter(
            disponible=True
        ).count(),

        'mascotas_no_disponibles': Mascota.objects.filter(
            disponible=False
        ).count(),

    }

    return render(
        request,
        'mascotas/gestionar_mascotas.html',
        contexto
    )


# ==========================================
# EDITAR MASCOTA
# ==========================================

@login_required(login_url='login')
@transaction.atomic
def editar_mascota(request, mascota_id):

    comprobar_administrador(request)

    mascota = get_object_or_404(
        Mascota.objects.select_for_update(),
        pk=mascota_id
    )

    tiene_adopcion_aprobada = SolicitudAdopcion.objects.filter(
        mascota=mascota,
        estado='Aprobada'
    ).exists()

    if request.method == 'POST':

        formulario = MascotaForm(
            request.POST,
            request.FILES,
            instance=mascota
        )

        if formulario.is_valid():

            mascota_editada = formulario.save(
                commit=False
            )

            if tiene_adopcion_aprobada:

                mascota_editada.disponible = False

            mascota_editada.save()

            messages.success(
                request,
                f'Los datos de {mascota_editada.nombre} '
                'se actualizaron correctamente.'
            )

            return redirect('gestionar_mascotas')

    else:

        formulario = MascotaForm(
            instance=mascota
        )

    return render(
        request,
        'mascotas/editar_mascota.html',
        {
            'formulario': formulario,
            'mascota': mascota,
            'tiene_adopcion_aprobada': (
                tiene_adopcion_aprobada
            )
        }
    )


# ==========================================
# ELIMINAR MASCOTA
# ==========================================

@login_required(login_url='login')
@transaction.atomic
def eliminar_mascota(request, mascota_id):

    comprobar_administrador(request)

    mascota = get_object_or_404(
        Mascota.objects.select_for_update(),
        pk=mascota_id
    )

    tiene_solicitudes = SolicitudAdopcion.objects.filter(
        mascota=mascota
    ).exists()

    if tiene_solicitudes:

        messages.error(
            request,
            'No puedes eliminar esta mascota porque '
            'tiene un historial de solicitudes. '
            'Puedes marcarla como no disponible.'
        )

        return redirect('gestionar_mascotas')

    if request.method == 'POST':

        nombre = mascota.nombre

        mascota.delete()

        messages.success(
            request,
            f'{nombre} fue eliminada correctamente.'
        )

        return redirect('gestionar_mascotas')

    return render(
        request,
        'mascotas/eliminar_mascota.html',
        {
            'mascota': mascota
        }
    )


# ==========================================
# GESTIONAR SOLICITUDES
# ==========================================

@login_required(login_url='login')
def gestionar_solicitudes(request):

    comprobar_administrador(request)

    solicitudes = SolicitudAdopcion.objects.select_related(
        'usuario',
        'mascota'
    ).order_by('-fecha')

    estado = request.GET.get(
        'estado', ''
    )

    if estado in (
        'Pendiente',
        'Aprobada',
        'Rechazada'
    ):

        solicitudes = solicitudes.filter(
            estado=estado
        )

    contexto = {

        'solicitudes': solicitudes,

        'estado_seleccionado': estado,

        'solicitudes_pendientes': SolicitudAdopcion.objects.filter(
            estado='Pendiente'
        ).count(),

        'solicitudes_aprobadas': SolicitudAdopcion.objects.filter(
            estado='Aprobada'
        ).count(),

        'solicitudes_rechazadas': SolicitudAdopcion.objects.filter(
            estado='Rechazada'
        ).count(),

    }

    return render(
        request,
        'mascotas/gestionar_solicitudes.html',
        contexto
    )


# ==========================================
# APROBAR SOLICITUD
# ==========================================

@login_required(login_url='login')
@require_POST
def aprobar_solicitud(request, solicitud_id):

    comprobar_administrador(request)

    try:

        with transaction.atomic():

            solicitud_inicial = get_object_or_404(
                SolicitudAdopcion,
                pk=solicitud_id
            )

            mascota = get_object_or_404(
                Mascota.objects.select_for_update(),
                pk=solicitud_inicial.mascota_id
            )

            solicitud = get_object_or_404(
                SolicitudAdopcion.objects.select_for_update(),
                pk=solicitud_id
            )

            if solicitud.estado != 'Pendiente':

                messages.warning(
                    request,
                    'Solo puedes aprobar solicitudes pendientes.'
                )

                return redirect('gestionar_solicitudes')

            adopcion_existente = SolicitudAdopcion.objects.filter(
                mascota=mascota,
                estado='Aprobada'
            ).exists()

            if not mascota.disponible or adopcion_existente:

                messages.error(
                    request,
                    'Esta mascota ya no está disponible.'
                )

                return redirect('gestionar_solicitudes')

            solicitud.estado = 'Aprobada'

            solicitud.save(
                update_fields=['estado']
            )

            mascota.disponible = False

            mascota.save(
                update_fields=['disponible']
            )

            SolicitudAdopcion.objects.filter(
                mascota=mascota,
                estado='Pendiente'
            ).exclude(
                pk=solicitud.pk
            ).update(
                estado='Rechazada'
            )

    except IntegrityError:

        messages.error(
            request,
            'No se pudo aprobar la solicitud.'
        )

        return redirect('gestionar_solicitudes')

    messages.success(
        request,
        f'¡La adopción de {mascota.nombre} fue aprobada!'
    )

    return redirect('gestionar_solicitudes')


# ==========================================
# RECHAZAR SOLICITUD
# ==========================================

@login_required(login_url='login')
@require_POST
def rechazar_solicitud(request, solicitud_id):

    comprobar_administrador(request)

    with transaction.atomic():

        solicitud = get_object_or_404(
            SolicitudAdopcion.objects.select_for_update(),
            pk=solicitud_id
        )

        if solicitud.estado != 'Pendiente':

            messages.warning(
                request,
                'Solo puedes rechazar solicitudes pendientes.'
            )

            return redirect('gestionar_solicitudes')

        solicitud.estado = 'Rechazada'

        solicitud.save(
            update_fields=['estado']
        )

    messages.success(
        request,
        'La solicitud fue rechazada correctamente.'
    )

    return redirect('gestionar_solicitudes')


# ==========================================
# GESTIONAR RESEÑAS
# ==========================================

@login_required(login_url='login')
def gestionar_resenas(request):

    comprobar_administrador(request)

    resenas = Resena.objects.select_related(
        'usuario'
    ).order_by('-fecha')

    contexto = {

        'resenas': resenas,

        'total_resenas': Resena.objects.count(),

        'resenas_5_estrellas': Resena.objects.filter(
            calificacion=5
        ).count(),

        'resenas_4_estrellas': Resena.objects.filter(
            calificacion=4
        ).count(),

        'resenas_bajas': Resena.objects.filter(
            calificacion__lte=3
        ).count(),

    }

    return render(
        request,
        'mascotas/gestionar_resenas.html',
        contexto
    )


# ==========================================
# GESTIONAR USUARIOS
# ==========================================

@login_required(login_url='login')
def gestionar_usuarios(request):

    comprobar_administrador(request)

    usuarios = User.objects.filter(
        is_staff=False,
        is_superuser=False
    ).annotate(

        total_solicitudes=Count(
            'solicitudadopcion',
            distinct=True
        ),

        total_resenas_usuario=Count(
            'resena',
            distinct=True
        )

    ).order_by('-date_joined')

    contexto = {

        'usuarios': usuarios,

        'total_usuarios': usuarios.count(),

        'usuarios_activos': usuarios.filter(
            is_active=True
        ).count(),

        'usuarios_inactivos': usuarios.filter(
            is_active=False
        ).count(),

    }

    return render(
        request,
        'mascotas/gestionar_usuarios.html',
        contexto
    )




# ==========================================
# EDITAR PERFIL
# ==========================================

@login_required(login_url='login')
def editar_perfil(request):

    if es_administrador(request.user):

        return redirect('admin:index')

    if request.method == 'POST':

        formulario = EditarPerfilForm(
            request.POST,
            instance=request.user
        )

        if formulario.is_valid():

            formulario.save()

            messages.success(
                request,
                '¡Tu perfil fue actualizado correctamente!'
            )

            return redirect('perfil')

        for errores in formulario.errors.values():

            for error in errores:

                messages.error(
                    request,
                    error
                )

    else:

        formulario = EditarPerfilForm(
            instance=request.user
        )

    return render(
        request,
        'mascotas/editar_perfil.html',
        {
            'formulario': formulario
        }
    )


# ==========================================
# CAMBIAR CONTRASEÑA
# ==========================================

@login_required(login_url='login')
def cambiar_contrasena(request):

    if es_administrador(request.user):

        return redirect('admin:index')

    if request.method == 'POST':

        formulario = PasswordChangeForm(
            user=request.user,
            data=request.POST
        )

        if formulario.is_valid():

            usuario = formulario.save()

            update_session_auth_hash(
                request,
                usuario
            )

            messages.success(
                request,
                '¡Tu contraseña fue actualizada correctamente!'
            )

            return redirect('perfil')

    else:

        formulario = PasswordChangeForm(
            user=request.user
        )

    for campo in formulario.fields.values():

        campo.widget.attrs['class'] = 'form-control'

    return render(
        request,
        'mascotas/cambiar_contrasena.html',
        {
            'formulario': formulario
        }
    )


# ==========================================
# PÁGINA NOSOTROS
# ==========================================

def nosotros(request):

    contexto = {

        'total_mascotas': Mascota.objects.count(),

        'mascotas_disponibles': Mascota.objects.filter(
            disponible=True
        ).count(),

        'total_adopciones': SolicitudAdopcion.objects.filter(
            estado='Aprobada'
        ).count(),

        'total_usuarios': User.objects.filter(
            is_staff=False,
            is_superuser=False
        ).count(),

    }

    return render(
        request,
        'mascotas/nosotros.html',
        contexto
    )


# ==========================================
# CHAT PRIVADO DEL USUARIO
# ==========================================

@login_required(login_url='login')
def chat_usuario(request):

    if request.user.is_superuser:

        return redirect('bandeja_mensajes')

    if request.user.is_staff:

        raise PermissionDenied(
            'No tienes acceso a esta sección.'
        )

    if request.method == 'POST':

        contenido = request.POST.get(
            'contenido', ''
        ).strip()

        if not contenido:

            messages.error(
                request,
                'No puedes enviar un mensaje vacío.'
            )

        elif len(contenido) > 2000:

            messages.error(
                request,
                'El mensaje no puede superar los 2000 caracteres.'
            )

        else:

            MensajeChat.objects.create(
                usuario=request.user,
                remitente='usuario',
                contenido=contenido
            )

            messages.success(
                request,
                '¡Mensaje enviado correctamente!'
            )

        return redirect('chat_usuario')

    MensajeChat.objects.filter(
        usuario=request.user,
        remitente='administrador',
        leido=False
    ).update(
        leido=True
    )

    conversacion = MensajeChat.objects.filter(
        usuario=request.user
    ).order_by(
        'fecha', 'id'
    )

    return render(
        request,
        'mascotas/chat_usuario.html',
        {
            'conversacion': conversacion
        }
    )


# ==========================================
# BANDEJA DE MENSAJES DEL ADMINISTRADOR
# ==========================================

@login_required(login_url='login')
def bandeja_mensajes(request):

    comprobar_administrador(request)

    usuarios = User.objects.filter(

        is_staff=False,

        is_superuser=False,

        mensajes_chat__isnull=False

    ).distinct().order_by(
        'username'
    )

    conversaciones = []

    for usuario in usuarios:

        mensajes_usuario = MensajeChat.objects.filter(
            usuario=usuario
        )

        ultimo_mensaje = mensajes_usuario.order_by(
            '-fecha',
            '-id'
        ).first()

        pendientes = mensajes_usuario.filter(
            remitente='usuario',
            leido=False
        ).count()

        if ultimo_mensaje is not None:

            conversaciones.append({

                'usuario': usuario,

                'ultimo_mensaje': ultimo_mensaje,

                'pendientes': pendientes,

            })

    conversaciones.sort(

        key=lambda item: (
            item['ultimo_mensaje'].fecha,
            item['ultimo_mensaje'].id
        ),

        reverse=True

    )

    total_pendientes = MensajeChat.objects.filter(

        remitente='usuario',

        leido=False,

        usuario__is_staff=False,

        usuario__is_superuser=False

    ).count()

    return render(
        request,
        'mascotas/bandeja_mensajes.html',
        {
            'conversaciones': conversaciones,
            'total_pendientes': total_pendientes
        }
    )


# ==========================================
# CHAT DEL ADMINISTRADOR
# ==========================================

@login_required(login_url='login')
def chat_administrador(request, usuario_id):

    comprobar_administrador(request)

    usuario_chat = get_object_or_404(

        User,

        pk=usuario_id,

        is_staff=False,

        is_superuser=False

    )

    if not MensajeChat.objects.filter(
        usuario=usuario_chat
    ).exists():

        messages.warning(
            request,
            'Este usuario todavía no tiene una conversación.'
        )

        return redirect('bandeja_mensajes')

    if request.method == 'POST':

        contenido = request.POST.get(
            'contenido', ''
        ).strip()

        if not contenido:

            messages.error(
                request,
                'No puedes enviar una respuesta vacía.'
            )

        elif len(contenido) > 2000:

            messages.error(
                request,
                'La respuesta no puede superar los 2000 caracteres.'
            )

        else:

            MensajeChat.objects.create(
                usuario=usuario_chat,
                remitente='administrador',
                contenido=contenido
            )

            messages.success(
                request,
                '¡Respuesta enviada correctamente!'
            )

        return redirect(
            'chat_administrador',
            usuario_id=usuario_chat.id
        )

    MensajeChat.objects.filter(

        usuario=usuario_chat,

        remitente='usuario',

        leido=False

    ).update(
        leido=True
    )

    conversacion = MensajeChat.objects.filter(
        usuario=usuario_chat
    ).order_by(
        'fecha', 'id'
    )

    return render(
        request,
        'mascotas/chat_administrador.html',
        {
            'usuario_chat': usuario_chat,
            'conversacion': conversacion
        }
    )


# ==========================================
# FIN DEL ARCHIVO VIEWS.PY
# HUELLITAS DE AMOR
# ==========================================