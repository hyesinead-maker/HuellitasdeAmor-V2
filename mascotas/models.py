from django.db import models
from django.db.models import Q
from django.contrib.auth.models import User


# ==========================================
# MODELO DE MASCOTAS
# ==========================================

class Mascota(models.Model):

    ESPECIES = [
        ('Perro', 'Perro'),
        ('Gato', 'Gato'),
        ('Conejo', 'Conejo'),
        ('Tortuga', 'Tortuga'),
        ('Hamster', 'Hámster'),
        ('Ave', 'Ave'),
        ('Pez', 'Pez'),
        ('Raton', 'Ratón'),
        ('Cobaya', 'Cobaya (cuyo)'),
        ('Huron', 'Hurón'),
        ('Reptil', 'Reptil'),
        ('Otro', 'Otro'),
    ]

    TAMANOS = [
        ('pequeno', 'Pequeño'),
        ('mediano', 'Mediano'),
        ('grande', 'Grande'),
    ]

    SEXOS = [
        ('macho', 'Macho'),
        ('hembra', 'Hembra'),
    ]

    nombre = models.CharField(
        max_length=100
    )

    especie = models.CharField(
        max_length=20,
        choices=ESPECIES
    )

    raza = models.CharField(
        max_length=100,
        blank=True
    )

    edad = models.PositiveIntegerField(
        help_text="Edad aproximada en meses"
    )

    tamano = models.CharField(
        max_length=20,
        choices=TAMANOS,
        blank=True,
        default='',
        verbose_name='Tamaño'
    )

    sexo = models.CharField(
        max_length=20,
        choices=SEXOS,
        blank=True,
        default=''
    )

    vacunado = models.BooleanField(
        null=True,
        blank=True,
        default=None
    )

    esterilizado = models.BooleanField(
        null=True,
        blank=True,
        default=None
    )

    descripcion = models.TextField()

    foto = models.ImageField(
        upload_to='mascotas/',
        blank=True,
        null=True
    )

    disponible = models.BooleanField(
        default=True
    )

    fecha_registro = models.DateTimeField(
        auto_now_add=True
    )

    # ======================================
    # EDAD EN FORMATO LEGIBLE
    # ======================================

    @property
    def edad_formateada(self):

        if self.edad < 12:

            if self.edad == 1:
                return "1 mes"

            return f"{self.edad} meses"

        anos = self.edad // 12
        meses = self.edad % 12

        texto = f"{anos} año" if anos == 1 else f"{anos} años"

        if meses == 1:
            texto += " y 1 mes"

        elif meses > 1:
            texto += f" y {meses} meses"

        return texto

    # ======================================
    # ETAPA DE VIDA
    # ======================================

    @property
    def etapa_vida(self):

        if self.edad < 12:
            return "Cachorro"

        elif self.edad < 84:
            return "Adulto"

        return "Mayor"

    def __str__(self):
        return self.nombre


# ==========================================
# MODELO DE SOLICITUDES DE ADOPCIÓN
# ==========================================

class SolicitudAdopcion(models.Model):

    ESTADOS = [
        ('Pendiente', 'Pendiente'),
        ('Aprobada', 'Aprobada'),
        ('Rechazada', 'Rechazada'),
    ]

    usuario = models.ForeignKey(
        User,
        on_delete=models.CASCADE
    )

    mascota = models.ForeignKey(
        Mascota,
        on_delete=models.CASCADE
    )

    estado = models.CharField(
        max_length=20,
        choices=ESTADOS,
        default='Pendiente'
    )

    mensaje = models.TextField(
        blank=True
    )

    fecha = models.DateTimeField(
        auto_now_add=True
    )

    # ======================================
    # RESTRICCIONES DE SEGURIDAD
    # ======================================

    class Meta:

        constraints = [

            models.UniqueConstraint(
                fields=['usuario', 'mascota'],
                name='solicitud_unica_usuario_mascota'
            ),

            models.UniqueConstraint(
                fields=['mascota'],
                condition=Q(estado='Aprobada'),
                name='una_aprobacion_por_mascota'
            ),

        ]

    def __str__(self):

        return (
            f"{self.usuario.username} - "
            f"{self.mascota.nombre}"
        )


# ==========================================
# MODELO DE RESEÑAS
# ==========================================

class Resena(models.Model):

    CALIFICACIONES = [
        (1, '1 estrella'),
        (2, '2 estrellas'),
        (3, '3 estrellas'),
        (4, '4 estrellas'),
        (5, '5 estrellas'),
    ]

    usuario = models.ForeignKey(
        User,
        on_delete=models.CASCADE
    )

    titulo = models.CharField(
        max_length=150
    )

    comentario = models.TextField()

    calificacion = models.IntegerField(
        choices=CALIFICACIONES,
        default=5
    )

    fecha = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):

        return (
            f"{self.titulo} - "
            f"{self.usuario.username}"
        )


# ==========================================
# MODELO DE MENSAJES DEL CHAT
# ==========================================

class MensajeChat(models.Model):

    usuario = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='mensajes_chat'
    )

    REMITENTES = [
        ('usuario', 'Usuario'),
        ('administrador', 'Administrador'),
    ]

    remitente = models.CharField(
        max_length=20,
        choices=REMITENTES
    )

    contenido = models.TextField(
        max_length=2000
    )

    fecha = models.DateTimeField(
        auto_now_add=True
    )

    leido = models.BooleanField(
        default=False
    )

    class Meta:

        ordering = ['fecha', 'id']

        verbose_name = 'Mensaje de chat'
        verbose_name_plural = 'Mensajes de chat'

    def __str__(self):

        return (
            f"{self.get_remitente_display()} - "
            f"{self.usuario.username} - "
            f"{self.fecha:%d/%m/%Y %H:%M}"
        )


# ==========================================
# MODELO DE MASCOTAS FAVORITAS
# ==========================================

class Favorito(models.Model):

    usuario = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='favoritos'
    )

    mascota = models.ForeignKey(
        Mascota,
        on_delete=models.CASCADE,
        related_name='favoritos'
    )

    fecha = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:

        ordering = ['-fecha']

        verbose_name = 'Mascota favorita'
        verbose_name_plural = 'Mascotas favoritas'

        constraints = [

            models.UniqueConstraint(
                fields=['usuario', 'mascota'],
                name='favorito_unico_usuario_mascota'
            ),

        ]

    def __str__(self):

        return (
            f"{self.usuario.username} - "
            f"{self.mascota.nombre}"
        )