"""
Motor de seguridad PDF: cifrado y descifrado usando pikepdf.
Soporta contraseñas de usuario y de propietario (AES-256).
"""
import pikepdf
import os


def encrypt_pdf(
    input_path: str,
    output_path: str,
    user_password: str,
    owner_password: str = None,
    progress_callback=None,
    status_callback=None
) -> str:
    """
    Cifra un PDF con contraseña usando AES-256.

    Args:
        input_path: Ruta del PDF original.
        output_path: Ruta del PDF cifrado.
        user_password: Contraseña para abrir el PDF.
        owner_password: Contraseña de propietario (si None, igual a user_password).
        progress_callback: Callback de progreso.
        status_callback: Callback de estado.

    Returns:
        Ruta del archivo cifrado.
    """
    if not user_password:
        raise ValueError("Se requiere una contraseña de usuario.")

    if owner_password is None:
        owner_password = user_password

    if status_callback:
        status_callback("Abriendo PDF para cifrar...")

    if progress_callback:
        progress_callback(20)

    # Abrir PDF (puede estar sin contraseña)
    pdf = pikepdf.open(input_path)

    if status_callback:
        status_callback("Aplicando cifrado AES-256...")

    if progress_callback:
        progress_callback(60)

    # Configuración de cifrado
    permissions = pikepdf.Permissions(
        accessibility=True,
        extract=False,
        modify_annotation=False,
        modify_assembly=False,
        modify_form=False,
        modify_other=False,
        print_highres=True,
        print_lowres=True,
    )

    encryption = pikepdf.Encryption(
        user=user_password,
        owner=owner_password,
        R=6,  # AES-256 (PDF 2.0)
        allow=permissions,
    )

    pdf.save(output_path, encryption=encryption)
    pdf.close()

    if progress_callback:
        progress_callback(100)
    if status_callback:
        status_callback(f"✓ PDF cifrado guardado: {os.path.basename(output_path)}")

    return output_path


def decrypt_pdf(
    input_path: str,
    output_path: str,
    password: str,
    progress_callback=None,
    status_callback=None
) -> str:
    """
    Descifra un PDF protegido con contraseña.

    Args:
        input_path: Ruta del PDF cifrado.
        output_path: Ruta del PDF descifrado.
        password: Contraseña del PDF.

    Returns:
        Ruta del archivo descifrado.
    """
    if status_callback:
        status_callback("Abriendo PDF protegido...")

    if progress_callback:
        progress_callback(20)

    try:
        pdf = pikepdf.open(input_path, password=password)
    except pikepdf.PasswordError:
        raise ValueError("Contraseña incorrecta. No se pudo abrir el PDF.")
    except Exception as e:
        raise ValueError(f"Error al abrir el PDF: {e}")

    if status_callback:
        status_callback("Eliminando protección...")

    if progress_callback:
        progress_callback(70)

    pdf.save(output_path)
    pdf.close()

    if progress_callback:
        progress_callback(100)
    if status_callback:
        status_callback(f"✓ Protección eliminada: {os.path.basename(output_path)}")

    return output_path


def is_encrypted(filepath: str) -> bool:
    """Verifica si un PDF está cifrado."""
    try:
        pdf = pikepdf.open(filepath)
        pdf.close()
        return False
    except pikepdf.PasswordError:
        return True
    except Exception:
        return False
