type ClaveNavegacion = "vista" | "conversacion";

export function leerNavegacion(clave: ClaveNavegacion): string | null {
    try {
        return sessionStorage.getItem(`asistente:${clave}`);
    } catch {
        return null;
    }
}

export function guardarNavegacion(clave: ClaveNavegacion, valor: string | null): void {
    try {
        if (valor === null) {
            sessionStorage.removeItem(`asistente:${clave}`);
        } else {
            sessionStorage.setItem(`asistente:${clave}`, valor);
        }
    } catch {
        // La aplicación puede funcionar sin almacenamiento del navegador
    }
}