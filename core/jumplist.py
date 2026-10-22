"""
Módulo de integración con la barra de tareas de Windows (JumpList Nativo).
Registra tareas rápidas en el menú contextual de Windows con iconos de alta resolución (.ico)
y argumentos de línea de comandos (--panel=<nombre>).
"""
import os
import sys
import logging

logger = logging.getLogger(__name__)

# Definición de tareas para el JumpList nativo
JUMPLIST_TASKS = [
    {
        "title": "Unir PDFs",
        "panel": "merge",
        "icon": "merge.ico",
        "description": "Combinar múltiples documentos PDF en un solo archivo",
    },
    {
        "title": "Comprimir PDF",
        "panel": "compress",
        "icon": "compress.ico",
        "description": "Reducir tamaño y optimizar peso de archivos PDF",
    },
    {
        "title": "Convertir PDF",
        "panel": "convert",
        "icon": "convert.ico",
        "description": "Convertir entre PDF y Office (Word, Excel, PowerPoint, Imágenes)",
    },
    {
        "title": "Organizar Páginas",
        "panel": "organize",
        "icon": "organize.ico",
        "description": "Reordenar, rotar y eliminar páginas interactivamente",
    },
    {
        "title": "Dividir PDF",
        "panel": "split",
        "icon": "split.ico",
        "description": "Extraer páginas o rangos específicos de un PDF",
    },
    {
        "title": "Proteger / Desproteger",
        "panel": "security",
        "icon": "security.ico",
        "description": "Cifrar o descifrar archivos PDF con contraseña AES-256",
    },
]


def init_jumplist(app_id: str = "juacortesva.suprapdfstudio.desktop.v102") -> bool:
    """
    Inicializa y registra las tareas de usuario en la JumpList nativa de Windows
    usando la API COM ICustomDestinationList y IShellLinkW.
    Retorna True si el registro fue exitoso, False en caso contrario o en plataformas no-Windows.
    """
    if sys.platform != "win32":
        return False

    try:
        import ctypes
        from ctypes import wintypes, HRESULT, POINTER, c_uint, c_wchar_p, c_int, Structure, byref
        import comtypes
        from comtypes import GUID, IUnknown, COMMETHOD

        from core.config import get_asset_path

        # ── Definiciones COM de Windows Shell ──
        CLSID_DestinationList = GUID("{77F10CF0-3DB5-4966-B520-B7C54FD35ED6}")
        CLSID_EnumerableObjectCollection = GUID("{2D3468C1-36A7-43B6-AC24-D3F02FD9607A}")
        CLSID_ShellLink = GUID("{00021401-0000-0000-C000-000000000046}")

        class IObjectArray(IUnknown):
            _iid_ = GUID("{92CA9DCD-5622-4BBA-A805-5E9F541BD8C9}")
            _methods_ = [
                COMMETHOD([], HRESULT, "GetCount", (["out"], POINTER(c_uint), "pcObjects")),
                COMMETHOD(
                    [],
                    HRESULT,
                    "GetAt",
                    (["in"], c_uint, "uiIndex"),
                    (["in"], POINTER(GUID), "riid"),
                    (["out"], POINTER(POINTER(IUnknown)), "ppv"),
                ),
            ]

        class IObjectCollection(IObjectArray):
            _iid_ = GUID("{5632B1A4-E38A-400A-928A-D4CD63230295}")
            _methods_ = [
                COMMETHOD([], HRESULT, "AddObject", (["in"], POINTER(IUnknown), "punk")),
                COMMETHOD([], HRESULT, "AddFromArray", (["in"], POINTER(IObjectArray), "poaSource")),
                COMMETHOD([], HRESULT, "RemoveObjectAt", (["in"], c_uint, "uiIndex")),
                COMMETHOD([], HRESULT, "Clear"),
            ]

        class ICustomDestinationList(IUnknown):
            _iid_ = GUID("{6332debf-87b5-4670-90c0-5e57b408a49e}")
            _methods_ = [
                COMMETHOD([], HRESULT, "SetAppID", (["in"], c_wchar_p, "pszAppID")),
                COMMETHOD(
                    [],
                    HRESULT,
                    "BeginList",
                    (["out"], POINTER(c_uint), "pcMinSlots"),
                    (["in"], POINTER(GUID), "riid"),
                    (["out"], POINTER(POINTER(IUnknown)), "ppv"),
                ),
                COMMETHOD(
                    [],
                    HRESULT,
                    "AppendCategory",
                    (["in"], c_wchar_p, "pszCategory"),
                    (["in"], POINTER(IObjectArray), "poa"),
                ),
                COMMETHOD([], HRESULT, "AppendKnownCategory", (["in"], c_uint, "category")),
                COMMETHOD([], HRESULT, "AddUserTasks", (["in"], POINTER(IObjectArray), "poa")),
                COMMETHOD([], HRESULT, "CommitList"),
                COMMETHOD(
                    [],
                    HRESULT,
                    "GetRemovedDestinations",
                    (["in"], POINTER(GUID), "riid"),
                    (["out"], POINTER(POINTER(IUnknown)), "ppv"),
                ),
                COMMETHOD([], HRESULT, "DeleteList", (["in"], c_wchar_p, "pszAppID")),
                COMMETHOD([], HRESULT, "AbortList"),
            ]

        class IShellLinkW(IUnknown):
            _iid_ = GUID("{000214F9-0000-0000-C000-000000000046}")
            _methods_ = [
                COMMETHOD(
                    [],
                    HRESULT,
                    "GetPath",
                    (["out"], c_wchar_p, "pszFile"),
                    (["in"], c_int, "cch"),
                    (["in", "out"], ctypes.c_void_p, "pfd"),
                    (["in"], c_uint, "fFlags"),
                ),
                COMMETHOD([], HRESULT, "GetIDList", (["out"], ctypes.c_void_p, "ppidl")),
                COMMETHOD([], HRESULT, "SetIDList", (["in"], ctypes.c_void_p, "pidl")),
                COMMETHOD([], HRESULT, "GetDescription", (["out"], c_wchar_p, "pszName"), (["in"], c_int, "cch")),
                COMMETHOD([], HRESULT, "SetDescription", (["in"], c_wchar_p, "pszName")),
                COMMETHOD([], HRESULT, "GetWorkingDirectory", (["out"], c_wchar_p, "pszDir"), (["in"], c_int, "cch")),
                COMMETHOD([], HRESULT, "SetWorkingDirectory", (["in"], c_wchar_p, "pszDir")),
                COMMETHOD([], HRESULT, "GetArguments", (["out"], c_wchar_p, "pszArgs"), (["in"], c_int, "cch")),
                COMMETHOD([], HRESULT, "SetArguments", (["in"], c_wchar_p, "pszArgs")),
                COMMETHOD([], HRESULT, "GetHotkey", (["out"], POINTER(ctypes.c_short), "pwHotkey")),
                COMMETHOD([], HRESULT, "SetHotkey", (["in"], ctypes.c_short, "wHotkey")),
                COMMETHOD([], HRESULT, "GetShowCmd", (["out"], POINTER(c_int), "piShowCmd")),
                COMMETHOD([], HRESULT, "SetShowCmd", (["in"], c_int, "iShowCmd")),
                COMMETHOD(
                    [],
                    HRESULT,
                    "GetIconLocation",
                    (["out"], c_wchar_p, "pszIconPath"),
                    (["in"], c_int, "cch"),
                    (["out"], POINTER(c_int), "piIcon"),
                ),
                COMMETHOD([], HRESULT, "SetIconLocation", (["in"], c_wchar_p, "pszIconPath"), (["in"], c_int, "iIcon")),
                COMMETHOD([], HRESULT, "SetRelativePath", (["in"], c_wchar_p, "pszPathRel"), (["in"], c_uint, "dwReserved")),
                COMMETHOD([], HRESULT, "Resolve", (["in"], wintypes.HWND, "hwnd"), (["in"], c_uint, "fFlags")),
                COMMETHOD([], HRESULT, "SetPath", (["in"], c_wchar_p, "pszFile")),
            ]

        class PROPVARIANT(Structure):
            _fields_ = [
                ("vt", wintypes.WORD),
                ("wReserved1", wintypes.WORD),
                ("wReserved2", wintypes.WORD),
                ("wReserved3", wintypes.WORD),
                ("pwszVal", c_wchar_p),
            ]

        class PROPERTYKEY(Structure):
            _fields_ = [
                ("fmtid", GUID),
                ("pid", c_uint),
            ]

        class IPropertyStore(IUnknown):
            _iid_ = GUID("{886d8eeb-8cf2-4446-8d02-cdba1dbdcf99}")
            _methods_ = [
                COMMETHOD([], HRESULT, "GetCount", (["out"], POINTER(c_uint), "cProps")),
                COMMETHOD([], HRESULT, "GetAt", (["in"], c_uint, "iProp"), (["out"], POINTER(PROPERTYKEY), "pkey")),
                COMMETHOD([], HRESULT, "GetValue", (["in"], POINTER(PROPERTYKEY), "key"), (["out"], POINTER(PROPVARIANT), "pv")),
                COMMETHOD([], HRESULT, "SetValue", (["in"], POINTER(PROPERTYKEY), "key"), (["in"], POINTER(PROPVARIANT), "propvar")),
                COMMETHOD([], HRESULT, "Commit"),
            ]

        PKEY_Title = PROPERTYKEY(GUID("{F29F85E0-4FF9-1068-AB91-08002B27B3D9}"), 2)
        PKEY_AppUserModel_ID = PROPERTYKEY(GUID("{9F4C2855-9F79-4B39-A8D0-E1D42DE1D5F3}"), 5)
        VT_LPWSTR = 31

        # Determinar ejecutable y argumentos según estemos en binario congelado (PyInstaller) o desarrollo
        is_frozen = getattr(sys, "frozen", False)
        if is_frozen:
            target_exe = sys.executable
            working_dir = os.path.dirname(target_exe)
            def get_task_args(panel_name: str) -> str:
                return f"--panel={panel_name}"
        else:
            target_exe = sys.executable
            working_dir = os.path.abspath(os.path.dirname(__file__))
            main_script = os.path.abspath(sys.argv[0])
            if not main_script.endswith(".py"):
                main_script = os.path.abspath("main.py")
            working_dir = os.path.dirname(main_script)
            def get_task_args(panel_name: str) -> str:
                return f'"{main_script}" --panel={panel_name}'

        # Crear colección de objetos COM
        task_collection = comtypes.CoCreateInstance(CLSID_EnumerableObjectCollection, interface=IObjectCollection)

        for task_def in JUMPLIST_TASKS:
            link = comtypes.CoCreateInstance(CLSID_ShellLink, interface=IShellLinkW)
            link.SetPath(target_exe)
            link.SetArguments(get_task_args(task_def["panel"]))
            link.SetWorkingDirectory(working_dir)
            if task_def.get("description"):
                link.SetDescription(task_def["description"])

            # Localizar archivo de icono .ico nativo
            icon_file = task_def["icon"]
            icon_path = get_asset_path(os.path.join("icons", icon_file))
            if not os.path.exists(icon_path):
                # Fallback al icono principal si el secundario no existiera
                icon_path = get_asset_path("icon.ico")

            if os.path.exists(icon_path):
                link.SetIconLocation(os.path.abspath(icon_path), 0)

            # Asignar título de tarea y AppUserModelID mediante IPropertyStore
            prop_store = link.QueryInterface(IPropertyStore)
            pv = PROPVARIANT()
            pv.vt = VT_LPWSTR
            pv.pwszVal = task_def["title"]
            prop_store.SetValue(byref(PKEY_Title), byref(pv))

            pv_app = PROPVARIANT()
            pv_app.vt = VT_LPWSTR
            pv_app.pwszVal = app_id
            prop_store.SetValue(byref(PKEY_AppUserModel_ID), byref(pv_app))

            prop_store.Commit()

            task_collection.AddObject(link)

        # Iniciar lista de destinos y confirmar las tareas
        dest_list = comtypes.CoCreateInstance(CLSID_DestinationList, interface=ICustomDestinationList)
        dest_list.SetAppID(app_id)
        slots, removed = dest_list.BeginList(byref(IObjectArray._iid_))
        try:
            dest_list.AppendCategory("Tareas de SupraPDF Studio", task_collection)
        except Exception:
            dest_list.AddUserTasks(task_collection)
        dest_list.CommitList()
        logger.info(f"JumpList nativo registrado con éxito en Windows para {app_id} (slots: {slots})")
        return True

    except Exception as e:
        logger.warning(f"No se pudo registrar JumpList nativo: {e}")
        return False
