import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import App from "./App";
import { ThemeProvider } from "./context/ThemeProvider";
import "./index.css";

const root = document.getElementById("root");

if (!root) {
    throw new Error("No se encontró el elemento raíz de la aplicación");
}

createRoot(root).render(
    <StrictMode>
        <ThemeProvider>
            <App />
        </ThemeProvider>
    </StrictMode>
);