# Guion de revisión | v2.4.1

La aplicación abre en inglés. Cambia a **Español** desde **Language / Idioma** en la barra superior; se conservan los filtros y datos de la sesión. Los archivos CSV y sus columnas conservan el esquema original.

1. **Cartera:** compara cohortes a la misma antigüedad. La vista histórica explica el contexto; no demuestra que una política nueva hubiera corregido la mora de la cartera vigente.
2. **408 adicionales:** la política B suma 408 aprobaciones sobre la A. Su PD media es 14,6%; 275 pertenecen al perfil de menor riesgo y 133 tienen mora previa. La pérdida adversa de ese grupo es COP 619,1 millones sobre COP 4.415 millones de exposición, **14,0%**. Es el margen para cubrir únicamente esa pérdida estimada; no incluye otros costos, horizonte de flujos ni rentabilidad.
3. **Si el modelo se queda corto:** la logística estima 18,0% frente a 20,7% observado en prueba. No sumes 2,7 puntos a todo el mundo. En el comparador, abre **Sensibilidad de PD**: con un multiplicador ilustrativo de odds de 1,25, B aprueba 1.206 en lugar de 1.381. Si no cambia sus aprobaciones y revalora ese mismo grupo, la pérdida adversa sube a COP 1.544 millones.
4. **Cierra honestamente:** los datos son sintéticos y la forma del generador está en [el documento correspondiente](docs/synthetic-data.md). La prueba posterior no se usa para recalibrar. Las configuraciones de tarjetas y pymes no son modelos validados para uso real.

La demo genera sus datos ficticios al abrirse. Las plantillas CSV solo contienen encabezados; la evidencia guardada son resultados agregados, no registros de préstamos. Si quieres cargar otros ejemplos en la app, genera sus CSV con `python tests/synthetic_cases.py`. Para reproducir las cifras y verificar los escenarios, consulta [la guía de verificación](docs/release-checks.md).
