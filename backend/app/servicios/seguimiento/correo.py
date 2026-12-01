"""Correos del sistema. Se registran siempre en la bandeja de salida; si hay SMTP configurado se envían."""
import smtplib
from email.message import EmailMessage

from sqlalchemy.orm import Session

from app.nucleo.configuracion import obtener_configuracion
from app.servicios.seguimiento.modelos import Notificacion


def enviar(sesion: Session, *, destinatario: str, asunto: str, cuerpo: str, tipo: str,
           solicitud_id: int | None = None) -> Notificacion:
    cfg = obtener_configuracion()
    aviso = Notificacion(solicitud_id=solicitud_id, destinatario=destinatario, tipo=tipo,
                         asunto=asunto, cuerpo=cuerpo)
    sesion.add(aviso)
    if cfg.smtp_servidor:
        mensaje = EmailMessage()
        mensaje["From"], mensaje["To"], mensaje["Subject"] = cfg.smtp_remitente, destinatario, asunto
        mensaje.set_content(cuerpo)
        try:
            with smtplib.SMTP(cfg.smtp_servidor, cfg.smtp_puerto, timeout=10) as servidor:
                if cfg.smtp_usuario:
                    servidor.starttls()
                    servidor.login(cfg.smtp_usuario, cfg.smtp_contrasena)
                servidor.send_message(mensaje)
            aviso.enviada = True
        except Exception as error:  # el correo nunca debe tumbar el trámite
            aviso.error = str(error)[:500]
    sesion.flush()
    return aviso
