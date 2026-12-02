from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import Mascota, Resena, SolicitudAdopcion


# ==========================================
# FORMULARIO DE REGISTRO DE USUARIOS
# ==========================================

class RegistroUsuarioForm(UserCreationForm):

    first_name = forms.CharField(
        label='Nombre',
        max_length=150,
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Escribe tu nombre'
        })
    )

    last_name = forms.CharField(
        label='Apellidos',
        max_length=150,
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Escribe tus apellidos'
        })
    )

    email = forms.EmailField(
        label='Correo electrónico',
        required=True,
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'ejemplo@correo.com'
        })
    )

    class Meta:

        model = User

        fields = [
            'first_name',
            'last_name',
            'username',
            'email',
            'password1',
            'password2'
        ]

        labels = {
            'username': 'Nombre de usuario'
        }

        widgets = {
            'username': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Elige un nombre de usuario'
            })
        }

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        for nombre_campo in self.fields:

            campo = self.fields[nombre_campo]

            campo.widget.attrs['class'] = 'form-control'

        self.fields['password1'].widget.attrs.update({
            'placeholder': 'Crea una contraseña',
            'autocomplete': 'new-password'
        })

        self.fields['password2'].widget.attrs.update({
            'placeholder': 'Confirma tu contraseña',
            'autocomplete': 'new-password'
        })

    def clean_email(self):

        email = self.cleaned_data['email'].strip().lower()

        if User.objects.filter(
            email__iexact=email
        ).exists():

            raise forms.ValidationError(
                'Este correo electrónico ya está registrado.'
            )

        return email


# ==========================================
# FORMULARIO DE RESEÑAS
# ==========================================

class ResenaForm(forms.ModelForm):

    class Meta:

        model = Resena

        fields = [
            'titulo',
            'comentario',
            'calificacion'
        ]

        labels = {
            'titulo': 'Título de tu reseña',
            'comentario': 'Cuéntanos tu experiencia',
            'calificacion': 'Calificación'
        }

        widgets = {

            'titulo': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': (
                    'Ejemplo: Una experiencia maravillosa'
                )
            }),

            'comentario': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': (
                    'Escribe aquí tu experiencia...'
                ),
                'rows': 5
            }),

            'calificacion': forms.Select(attrs={
                'class': 'form-control'
            })

        }


# ==========================================
# FORMULARIO ADMINISTRATIVO DE ADOPCIONES
# ==========================================

class SolicitudAdopcionAdminForm(forms.ModelForm):

    class Meta:

        model = SolicitudAdopcion

        fields = '__all__'

        labels = {
            'usuario': 'Solicitante',
            'mascota': 'Mascota',
            'estado': 'Estado de la solicitud',
            'mensaje': 'Mensaje del solicitante'
        }

        widgets = {

            'usuario': forms.Select(attrs={
                'class': 'form-control'
            }),

            'mascota': forms.Select(attrs={
                'class': 'form-control'
            }),

            'estado': forms.Select(attrs={
                'class': 'form-control'
            }),

            'mensaje': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 5
            })

        }

    def clean(self):

        cleaned_data = super().clean()

        estado = cleaned_data.get('estado')

        mascota = cleaned_data.get('mascota')

        if estado != 'Aprobada' or mascota is None:

            return cleaned_data

        otra_aprobada = SolicitudAdopcion.objects.filter(
            mascota=mascota,
            estado='Aprobada'
        ).exclude(
            pk=self.instance.pk
        ).exists()

        if otra_aprobada:

            self.add_error(
                'estado',
                'Esta mascota ya tiene una solicitud '
                'de adopción aprobada.'
            )

        aprobacion_existente = (
            self.instance.pk is not None
            and self.instance.estado == 'Aprobada'
            and self.instance.mascota_id == mascota.pk
        )

        if not aprobacion_existente and not mascota.disponible:

            self.add_error(
                'estado',
                'Esta mascota ya no está disponible '
                'para adopción.'
            )

        return cleaned_data


# ==========================================
# FORMULARIO PARA ADMINISTRAR MASCOTAS
# ==========================================

class MascotaForm(forms.ModelForm):

    class Meta:

        model = Mascota

        fields = [
            'nombre',
            'especie',
            'raza',
            'edad',
            'tamano',
            'sexo',
            'vacunado',
            'esterilizado',
            'descripcion',
            'foto',
            'disponible'
        ]

        labels = {

            'nombre': 'Nombre de la mascota',

            'especie': 'Especie',

            'raza': 'Raza',

            'edad': 'Edad (en meses)',

            'tamano': 'Tamaño',

            'sexo': 'Sexo',

            'vacunado': '¿Está vacunado?',

            'esterilizado': '¿Está esterilizado?',

            'descripcion': 'Descripción de la mascota',

            'foto': 'Fotografía',

            'disponible': 'Disponible para adopción'

        }

        widgets = {

            'nombre': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ejemplo: Max'
            }),

            'especie': forms.Select(attrs={
                'class': 'form-control'
            }),

            'raza': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ejemplo: Mestizo'
            }),

            'edad': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': 0,
                'placeholder': 'Ejemplo: 12'
            }),

            'tamano': forms.Select(attrs={
                'class': 'form-control'
            }),

            'sexo': forms.Select(attrs={
                'class': 'form-control'
            }),

            'vacunado': forms.NullBooleanSelect(
                attrs={
                    'class': 'form-control'
                }
            ),

            'esterilizado': forms.NullBooleanSelect(
                attrs={
                    'class': 'form-control'
                }
            ),

            'descripcion': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 5,
                'placeholder': (
                    'Describe su personalidad, historia, '
                    'cuidados y características...'
                )
            }),

            'foto': forms.ClearableFileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*'
            }),

            'disponible': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            })

        }

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        self.fields['tamano'].choices = [
            ('', 'Selecciona el tamaño')
        ] + list(Mascota.TAMANOS)

        self.fields['sexo'].choices = [
            ('', 'Selecciona el sexo')
        ] + list(Mascota.SEXOS)

        self.fields['vacunado'].widget.choices = [
            ('unknown', 'Sin información'),
            ('true', 'Sí'),
            ('false', 'No')
        ]

        self.fields['esterilizado'].widget.choices = [
            ('unknown', 'Sin información'),
            ('true', 'Sí'),
            ('false', 'No')
        ]

        self.fields['edad'].help_text = (
            'Ingresa la edad aproximada en meses. '
            'Por ejemplo, 24 meses equivalen a 2 años.'
        )

        self.fields['foto'].help_text = (
            'Selecciona una fotografía clara de la mascota.'
        )

    def clean_edad(self):

        edad = self.cleaned_data.get('edad')

        if edad is not None and edad < 0:

            raise forms.ValidationError(
                'La edad no puede ser negativa.'
            )

        return edad


# ==========================================
# FORMULARIO DE SOLICITUD DE ADOPCIÓN
# PARA USUARIOS
# ==========================================

class SolicitudAdopcionForm(forms.ModelForm):

    class Meta:

        model = SolicitudAdopcion

        fields = [
            'mensaje'
        ]

        labels = {
            'mensaje': '¿Por qué deseas adoptar esta mascota?'
        }

        widgets = {

            'mensaje': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 6,
                'maxlength': 2000,
                'placeholder': (
                    'Cuéntanos sobre tu hogar, tu experiencia '
                    'con mascotas y cómo cuidarías a tu '
                    'nuevo compañero.'
                )
            })

        }

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        self.fields['mensaje'].required = True

    def clean_mensaje(self):

        mensaje = self.cleaned_data.get(
            'mensaje', ''
        ).strip()

        if len(mensaje) < 20:

            raise forms.ValidationError(
                'Describe tus motivos para adoptar '
                'con al menos 20 caracteres.'
            )

        if len(mensaje) > 2000:

            raise forms.ValidationError(
                'El mensaje no puede superar '
                'los 2000 caracteres.'
            )

        return mensaje


# ==========================================
# FORMULARIO DE EDICIÓN DEL PERFIL
# ==========================================

class EditarPerfilForm(forms.ModelForm):

    class Meta:

        model = User

        fields = [
            'first_name',
            'last_name',
            'email'
        ]

        labels = {

            'first_name': 'Nombre',

            'last_name': 'Apellidos',

            'email': 'Correo electrónico'

        }

        widgets = {

            'first_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Tu nombre'
            }),

            'last_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Tus apellidos'
            }),

            'email': forms.EmailInput(attrs={
                'class': 'form-control',
                'placeholder': 'Tu correo electrónico'
            })

        }

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        self.fields['first_name'].required = True

        self.fields['last_name'].required = True

        self.fields['email'].required = True

    def clean_email(self):

        email = self.cleaned_data['email'].strip().lower()

        correo_existente = User.objects.filter(
            email__iexact=email
        ).exclude(
            pk=self.instance.pk
        ).exists()

        if correo_existente:

            raise forms.ValidationError(
                'Este correo electrónico pertenece '
                'a otra cuenta.'
            )

        return email