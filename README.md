# 💞 Matcha — Dating web application

[![42](https://img.shields.io/badge/42-Matcha-00babc?style=for-the-badge&logo=42)](https://www.42malaga.com/)
[![Web](https://img.shields.io/badge/Web-HTML%20%7C%20CSS%20%7C%20JavaScript-1572B6?style=for-the-badge&logo=html5&logoColor=white)](https://developer.mozilla.org/)
[![Database](https://img.shields.io/badge/Database-PostgreSQL%20%7C%20MySQL-4169E1?style=for-the-badge&logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![Security](https://img.shields.io/badge/Security-Secure%20by%20design-2E7D32?style=for-the-badge)](https://owasp.org/)

> **Alcance:** desarrollar una aplicación de citas segura, usable y explicable, desde la cuenta y el perfil hasta el match y el chat en tiempo real.

## 📚 Índice

- [💞 Matcha — Dating web application](#-matcha--dating-web-application)
  - [📚 Índice](#-índice)
  - [🎯 Objetivos](#-objetivos)
  - [🧭 Recorrido funcional](#-recorrido-funcional)
    - [Funcionalidad obligatoria](#funcionalidad-obligatoria)
    - [Comportamiento social y de descubrimiento](#comportamiento-social-y-de-descubrimiento)
    - [Notificaciones, conexión y moderación](#notificaciones-conexión-y-moderación)
  - [🏗️ Arquitectura de referencia](#️-arquitectura-de-referencia)
  - [🗃️ Modelo de datos inicial](#️-modelo-de-datos-inicial)
  - [🔐 Seguridad y privacidad](#-seguridad-y-privacidad)
  - [✅ Matriz de requisitos evaluables](#-matriz-de-requisitos-evaluables)
    - [Bonus del subject](#bonus-del-subject)
  - [📁 Estructura prevista](#-estructura-prevista)
  - [🚀 Flujo de desarrollo previsto](#-flujo-de-desarrollo-previsto)
  - [Prueba real de WebRTC entre dos dispositivos](#prueba-real-de-webrtc-entre-dos-dispositivos)
  - [✅ Definition of Done](#-definition-of-done)
  - [📚 Recursos](#-recursos)
  - [👤 Autor](#-autor)

Matcha es una aplicación web de citas. Su recorrido completo va desde el registro y la construcción del perfil hasta el descubrimiento de personas, el interés mutuo y el chat. El objetivo no es solo mostrar tarjetas bonitas: es diseñar un sistema seguro, usable y explicable que trate datos personales con cuidado.

Una analogía: el perfil es una tarjeta de presentación, el buscador es un escaparate con filtros y el “like” es llamar a una puerta. Solo cuando ambas personas abren la puerta aparece el chat.

## 🎯 Objetivos

- Construir una aplicación web full-stack con una base de datos relacional o orientada a grafos.
- Modelar usuarios, perfiles, preferencias, intereses, matches, bloqueos y mensajes.
- Aplicar validación tanto en cliente como en servidor.
- Diseñar una interfaz responsive compatible con Firefox y Chrome actuales.
- Practicar autenticación, sesiones, privacidad y seguridad de uploads.
- Crear una base de evaluación con al menos 500 perfiles distintos.

El subject permite elegir lenguaje, micro-framework, biblioteca de UI y servidor web. La decisión debe documentarse y respetar la restricción de crear manualmente las consultas; no se debe delegar el modelo de datos completo a un ORM.

## 🧭 Recorrido funcional

```text
Registro → verificación por email → perfil completo
     ↓
Descubrir → filtrar → ver perfil → expresar interés
     ↓
Interés recíproco → match → chat
```

### Funcionalidad obligatoria

- Registro con email, username, nombre, apellido y contraseña protegida.
- Rechazo de contraseñas comunes o de diccionario.
- Verificación de cuenta mediante enlace único.
- Login, logout accesible desde cualquier página y recuperación de contraseña.
- Perfil con género, preferencias sexuales, biografía, intereses y fotografías.
- Sugerencias de etiquetas populares del seed y controles para añadirlas al perfil.
- Búsqueda y filtrado de otros perfiles.
- Interés (“like”) y notificación de visitas/intereses según el subject.
- Chat únicamente cuando existe interés recíproco.
- Bloqueo y gestión de visibilidad.
- Base de datos con un mínimo de 500 perfiles.
- Programación de una consulta/cita y consulta de la lista de próximas citas.
- Galería personal de hasta cinco fotos con carga por arrastre, rotación y filtros básicos.
- Mapa interactivo de perfiles compatibles; compartir ubicación es opcional y las coordenadas se redondean antes de mostrarse.
- Llamadas de audio/vídeo WebRTC entre matches, con señalización Socket.IO y permiso de cámara/micrófono solicitado por el navegador.
- Inicio de sesión y vinculación de cuentas con 42 Intra OAuth 2.0.
- Navegación agrupada con menús exclusivos que se cierran al hacer clic fuera o pulsar Escape, acceso directo desde las notificaciones de mensajes y selector de diez idiomas. Las 228 cadenas literales de interfaz pasadas por el traductor están cubiertas en los nueve idiomas destino; el árabe activa RTL. Algunos estados escritos directamente en JavaScript y errores dinámicos del servidor todavía pueden aparecer en inglés.
- Favicon 🍵 en formato SVG para identificar la aplicación en la pestaña del navegador.

Las citas se proponen desde una conversación entre matches. La otra persona puede aceptar o rechazar; cualquiera de las dos puede cancelar una propuesta o cita aceptada. Las horas se interpretan en `APP_TIMEZONE` (por defecto `Europe/Madrid`) y el servidor rechaza fechas pasadas y horas locales inexistentes por cambios de reloj.

### Comportamiento social y de descubrimiento

- Sugerencias alineadas con la orientación sexual; si no se informa, se considera bisexual por defecto.
- El perfil de otra persona indica si el like es mutuo, entrante o ya enviado.
- Las sugerencias requieren compatibilidad recíproca y muestran solo perfiles verificados, activos, completos y con foto; se ordenan por tags compartidos, distancia (ubicaciones desconocidas al final) y fame rating.
- `bisexual` y `other` no restringen la compatibilidad; `heterosexual` busca el género binario opuesto y `homosexual` el mismo género. Los bloqueos y likes ya enviados excluyen perfiles de sugerencias.
- Ranking explicable por proximidad, intereses compartidos y mayor fame rating.
- Búsqueda avanzada por edad, rango de fame, ubicación y una o varias etiquetas.
- Ordenación y filtros por edad, ubicación, fame rating y etiquetas.
- Geolocalización GPS hasta el barrio con consentimiento explícito; alternativa manual de ciudad/barrio y posibilidad de modificarla.
- Fame rating público, consistente y relevante, con fórmula documentada.
- Visitas registradas en el historial privado de visitantes (`/profile/visits`); se ocultan cuentas bloqueadas o no elegibles.
- Estado online o última conexión visible, sin revelar email ni contraseña.

El fame rating va de 0 a 100 y se recalcula en PostgreSQL al cambiar el perfil o las interacciones:
20 puntos por perfil completo; hasta 10 por fotos (2 por foto), hasta 10 por intereses,
hasta 30 por likes recibidos (3 por like), hasta 20 por visitantes únicos y hasta 10 por matches
(2 por match). Cada componente tiene un tope para que el score no crezca sin límite.

### Notificaciones, conexión y moderación

- Notificaciones en tiempo real, con un retraso máximo de 10 segundos, para like, visita, mensaje, like recíproco y unlike.
- Indicador de notificaciones y mensajes no leídos desde cualquier página.
- Like/unlike sobre el perfil; no se puede dar like sin foto de perfil.
- Match solo cuando el interés es recíproco; el estado de conexión debe ser visible.
- Reporte de perfiles falsos.
- Bloqueo que elimina al usuario de resultados y sugerencias, detiene notificaciones y deshabilita el chat en ambas direcciones.
- Chat en tiempo real entre usuarios conectados, con retraso máximo de 10 segundos.

Los nombres visibles de acciones deben ser respetuosos y claros; la terminología no debe convertir a las personas en simples objetos de puntuación.

## 🏗️ Arquitectura de referencia

```text
Browser
   │ HTTPS
   ▼
Web server ── Router/controllers ── Services
                                  ├── Auth & sessions
                                  ├── Matching & search
                                  ├── Chat
                                  └── Notifications
                                         │
                                         ▼
                                  Relational database
                                  + protected uploads
```

Una separación útil es mantener la lógica de negocio fuera de las vistas: una regla como “solo se puede chatear después de un match” debe cumplirse en el servidor aunque alguien manipule el JavaScript del navegador.

## 🗃️ Modelo de datos inicial

```text
users ── profiles ── profile_photos
  │          │
  ├── preferences
  ├── interests ── matches
  ├── profile_views
  ├── blocks
  └── conversations ── messages
```

Las relaciones y nombres finales deben adaptarse a la implementación. Las contraseñas se almacenan con un algoritmo de hash moderno; nunca se guardan ni se imprimen en claro.

## 🔐 Seguridad y privacidad

- Consultas parametrizadas para impedir SQL injection.
- Escape contextual de salida y protección contra XSS.
- Tokens CSRF en formularios que cambian estado.
- Cookies `Secure`, `HttpOnly` y `SameSite` cuando el despliegue lo permita.
- Rate limiting en login, recuperación y acciones sensibles.
- Validación de tipo, tamaño, extensión y contenido real de imágenes.
- Nombres de archivo aleatorios y uploads fuera de la ruta ejecutable.
- No exponer stack traces, tokens ni datos personales en errores.
- Autorizar cada operación en servidor, no confiar en IDs enviados por el cliente.
- Política clara de borrado, bloqueo y minimización de datos.

## ✅ Matriz de requisitos evaluables

La matriz cruza cada punto de la evaluación con los requisitos del subject del proyecto. Las rutas y pruebas citadas son evidencia para preparar la defensa, no una calificación. Las casillas manuales siguen pendientes hasta completar cada escenario con una instalación limpia y el evaluador; no se debe declarar el mandatory perfecto si alguno falla.

| Criterio de `en_eval.pdf` | Evidencia automatizada / implementación | Comprobación manual pendiente |
|---|---|---|
| Preliminares: micro-framework, SQL relacional, secretos solo en `.env`, sin librerías de tracking | Flask y consultas SQL parametrizadas; configuración en [`app/config.py`](./app/config.py), [`database/`](./database/) y [`requirements.txt`](./requirements.txt) | [ ] Revisar el clon y dependencias con el evaluador; confirmar que no hay secretos en Git ni ORM/validator/User Account Manager prohibidos |
| Instalación, arranque y seed | [`docker-compose.yml`](./docker-compose.yml), [`scripts/seed.py`](./scripts/seed.py), [`tests/test_seed.py`](./tests/test_seed.py); CSS Tailwind compilado y servido localmente | [ ] Clonar en carpeta vacía, instalar desde cero, arrancar sin errores/avisos de CDN y comprobar en PostgreSQL al menos 500 perfiles distintos |
| Seguridad mínima: contraseñas, formularios/uploads y SQL injection | [`app/services/auth_service.py`](./app/services/auth_service.py), [`app/utils/files.py`](./app/utils/files.py), repositorios con parámetros SQL y pruebas de auth/uploads | [ ] Probar entradas inválidas y manipulación de parámetros; verificar hashes en la base sin revelar contraseñas |
| Registro, cuenta verificable y perfil extendido | Rutas y servicios de [`app/routes/auth.py`](./app/routes/auth.py), [`app/routes/profile.py`](./app/routes/profile.py), [`app/services/profile_service.py`](./app/services/profile_service.py); máximo de cinco fotos y sugerencias de tags populares desde [`app/repositories/profile_repository.py`](./app/repositories/profile_repository.py) | [ ] Registrar usuario; abrir el enlace de MailHog; completar y luego editar perfil, etiquetas y datos de cuenta; validar que no se supera el límite de fotos |
| Login, recuperación y logout desde cualquier página | [`app/routes/auth.py`](./app/routes/auth.py) y formularios de [`app/templates/auth/`](./app/templates/auth/) | [ ] Probar acceso con username, reset por email y logout |
| Consultas/citas | [`app/routes/dates.py`](./app/routes/dates.py), [`app/services/date_service.py`](./app/services/date_service.py) | [ ] Crear propuesta entre matches, aceptarla/rechazarla, consultar próximas citas y cancelar |
| Sugerencias compatibles y estrategia de ranking | [`app/services/matching_service.py`](./app/services/matching_service.py), [`app/repositories/suggestions_repository.py`](./app/repositories/suggestions_repository.py), [`tests/test_matching_service.py`](./tests/test_matching_service.py), [`tests/test_suggestions_repository.py`](./tests/test_suggestions_repository.py); compatibilidad por orientación, tags, proximidad y fame | [ ] Explicar el ranking y verificar casos de orientación omitida (default bisexual), bloqueos, likes previos y perfiles sin foto/incompletos |
| Búsqueda avanzada; ordenación y filtros | Rutas `/browse/search` y `/browse/suggestions`, paginación y validación en [`app/services/matching_service.py`](./app/services/matching_service.py) | [ ] Probar rangos de edad/fame, ubicación y tags; ordenar/filtrar ambos listados por edad, ubicación, fame y tags |
| Geolocalización con consentimiento y alternativa manual | Perfil en [`app/templates/profile/me.html`](./app/templates/profile/me.html), validación en [`app/services/profile_service.py`](./app/services/profile_service.py) | [ ] Aceptar y denegar GPS; editar ciudad/barrio manualmente; comprobar que se puede cambiar la ubicación y que el mapa requiere consentimiento separado |
| Fame rating público y explicable | Cálculo/migración en [`database/migrations/02-fame-rating.sql`](./database/migrations/02-fame-rating.sql) | [ ] Explicar la fórmula y comprobar que la puntuación se actualiza con perfil e interacciones |
| Notificaciones en tiempo real (like, visita, mensaje, reciprocidad, unlike) y pendientes globales | [`app/services/notification_service.py`](./app/services/notification_service.py), [`app/routes/notifications.py`](./app/routes/notifications.py), Socket.IO y contadores de [`app/static/js/main.js`](./app/static/js/main.js) | [ ] Con dos cuentas, comprobar cada evento en menos de 10 s y el indicador desde distintas páginas |
| Perfil ajeno: privacidad, fame, online/última conexión e historial de visitas | [`app/repositories/profile_repository.py`](./app/repositories/profile_repository.py), [`app/templates/profile/view.html`](./app/templates/profile/view.html), [`app/routes/profile.py`](./app/routes/profile.py) | [ ] Confirmar que no se exponen email/contraseña y que se registra la visita |
| Like/unlike y estado mutuo visible; sin foto no se puede dar like | [`app/services/matching_service.py`](./app/services/matching_service.py), [`app/templates/profile/view.html`](./app/templates/profile/view.html), [`app/templates/browse/likes.html`](./app/templates/browse/likes.html) | [ ] Probar like, unlike, reciprocidad y ausencia de foto; confirmar estados de match/like en el perfil |
| Reportes y bloqueos | [`app/routes/profile.py`](./app/routes/profile.py), [`app/services/social_service.py`](./app/services/social_service.py) | [ ] Bloquear y reportar; verificar que el bloqueo elimina perfiles de sugerencias/búsqueda, silencia avisos y deshabilita chat en ambas direcciones |
| Chat en tiempo real y avisos de mensajes nuevos | [`app/routes/chat.py`](./app/routes/chat.py), [`app/services/chat_service.py`](./app/services/chat_service.py), [`tests/test_socket_events.py`](./tests/test_socket_events.py) | [ ] Chatear entre dos cuentas conectadas y comprobar entrega en menos de 10 s y acceso al mensaje no leído desde cualquier página |
| Compatibilidad y móvil | Plantillas responsive en [`app/templates/`](./app/templates/) y CSS en [`app/static/css/`](./app/static/css/) | [ ] Repetir flujos principales en versiones actuales de Firefox y Chrome, además de móvil y viewport muy estrecho |

### Bonus del subject

El subject enumera cinco posibles bonus. El evaluador solo los considera si el mandatory completo funciona sin fallos.

| Bonus | Evidencia en el repositorio | Prueba manual pendiente |
|---|---|---|
| OmniAuth / OAuth | Integración opcional 42 Intra en [`app/routes/auth.py`](./app/routes/auth.py) | [ ] Autorizar inicio y vinculación con credenciales propias de evaluación |
| Galería con carga drag-and-drop y edición | [`app/templates/profile/me.html`](./app/templates/profile/me.html), [`app/static/js/main.js`](./app/static/js/main.js), [`app/utils/files.py`](./app/utils/files.py) | [ ] Cargar, rotar, aplicar filtro, seleccionar foto de perfil y borrar |
| Mapa interactivo con GPS | [`app/routes/browse.py`](./app/routes/browse.py), [`app/templates/browse/map.html`](./app/templates/browse/map.html), [`app/static/js/map.js`](./app/static/js/map.js) | [ ] Probar permiso, consentimiento de compartir y posiciones aproximadas |
| Audio/vídeo para matches | Señalización en [`app/routes/chat.py`](./app/routes/chat.py), [`app/static/js/chat-call.js`](./app/static/js/chat-call.js) y configuración ICE | [ ] Completar una llamada real entre dos dispositivos; la guía siguiente cubre HTTPS, permisos, ICE y TURN |
| Programar encuentros/eventos | [`app/routes/dates.py`](./app/routes/dates.py), [`app/services/date_service.py`](./app/services/date_service.py) | [ ] Completar el ciclo de propuesta/confirmación/cancelación entre dos cuentas |

Los errores legítimos deben usar códigos HTTP apropiados (400/401/403/404, etc.) y feedback controlado; ocultar un fallo devolviendo siempre `200 OK` es incorrecto. No se deben incluir librerías de tracking de errores como Sentry o Raven.

## 📁 Estructura prevista

```text
matcha/
├── README.md
├── src/
│   ├── controllers/
│   ├── services/
│   ├── repositories/
│   └── views/
├── public/
│   ├── css/
│   └── js/
├── database/
│   ├── schema.sql
│   └── seed.sql
├── tests/
└── docker-compose.yml
```

La estructura anterior es el contrato inicial de organización: la implementación puede añadir módulos, pero debe conservar una separación clara entre HTTP, negocio, persistencia, vistas y recursos públicos.

El árbol inicial contiene plantillas y puntos de entrada (`.env.example`, Compose y SQL), no una aplicación funcional. `CHANGE_ME` y las imágenes de infraestructura deben resolverse antes de ejecutar el entorno.

## 🚀 Flujo de desarrollo previsto

Tailwind se compila localmente con la versión fijada en `package-lock.json`; el CSS generado se incluye en el repositorio y Docker no necesita Node.js para ejecutar la aplicación. Si cambias clases en plantillas o JavaScript, regenera los estilos con Node.js y npm:

```bash
npm ci
npm run build:css
```

```bash
# Flujo de desarrollo
cp .env.example .env
openssl rand -hex 32 # Copia el resultado como SECRET_KEY; usa una contraseña local fuerte para PostgreSQL
docker compose up --build -d
docker compose exec app python -m scripts.seed
```

El seed es idempotente y crea 500 perfiles sintéticos completos, con intereses, ubicación y avatares locales. Los secretos y datos de desarrollo deben permanecer fuera del control de versiones.

En una instalación nueva, Compose aplica las migraciones de fame rating, consentimiento del mapa y cuentas OAuth.
Para una base ya inicializada, aplicar cada migración explícitamente:

```bash
docker compose exec -T db sh -c 'psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB"' \
  < database/migrations/02-fame-rating.sql
docker compose exec -T db sh -c 'psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB"' \
  < database/migrations/03-map-location-consent.sql
docker compose exec -T db sh -c 'psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB"' \
  < database/migrations/04-oauth-accounts.sql
```

El mapa solo incluye perfiles compatibles que hayan activado por separado la opción de compartir ubicación. Los puntos se redondean a dos decimales y no exponen coordenadas GPS exactas.
Las llamadas usan `RTC_ICE_SERVERS` para servidores STUN/TURN. El valor se configura como JSON en `.env`; para redes con NAT restrictivo se recomienda un TURN propio con credenciales temporales.
Para habilitar 42 Intra, registra `FORTYTWO_REDIRECT_URI` como callback en la aplicación OAuth de 42 y configura `FORTYTWO_CLIENT_ID` y `FORTYTWO_CLIENT_SECRET` solo en `.env`. Los emails que ya pertenezcan a cuentas Matcha no se vinculan automáticamente: primero inicia sesión y autoriza la vinculación desde el perfil.

## Prueba real de WebRTC entre dos dispositivos

Esta prueba requiere dos cuentas Matcha distintas con un match mutuo, dos dispositivos con cámara/micrófono y una aplicación accesible desde ambos. No sirve abrir `localhost` en el segundo dispositivo: `localhost` apunta al propio dispositivo. En producción o en una red real, usa HTTPS con certificado confiable para el nombre/IP que abrirán ambos clientes. Los navegadores normalmente solo permiten `getUserMedia` en contextos seguros (HTTPS; `localhost` es la excepción para pruebas en el mismo equipo).

1. **Prepara el acceso seguro.** Despliega la aplicación detrás de un proxy HTTPS o usa un certificado local confiable en todos los dispositivos. Configura `APP_URL` con la URL HTTPS accesible desde ambos y `SESSION_COOKIE_SECURE=true`, permite el puerto HTTPS en el firewall y no publiques PostgreSQL, Redis ni MailHog.
2. **Configura ICE.** El ejemplo del `.env.example` usa STUN:

   ```dotenv
   RTC_ICE_SERVERS=[{"urls":"stun:stun.l.google.com:19302"}]
   ```

   STUN ayuda a descubrir rutas directas, pero no retransmite medios ni garantiza que dos redes con NAT/firewalls restrictivos conecten. Si ICE falla, configura un servicio TURN accesible. El formato aceptado por el cliente es una lista JSON de servidores ICE, por ejemplo:

   ```dotenv
   RTC_ICE_SERVERS=[{"urls":"stun:stun.l.google.com:19302"},{"urls":"turn:turn.example.net:3478?transport=udp","username":"<usuario-temporal>","credential":"<credencial-temporal>"}]
   ```

   Sustituye el host y los valores de ejemplo por datos de tu proveedor TURN. Abre en el firewall los puertos de escucha y relay que indique ese proveedor. El navegador recibe la configuración ICE, por lo que no uses credenciales permanentes ni pegues secretos en capturas o repositorios; utiliza credenciales temporales de corta duración, con cuotas y permisos limitados, y rótalas si se filtran. Reinicia la aplicación después de cambiar `.env`.
3. **Comprueba los dispositivos y permisos.** Actualiza Chrome o Firefox, cierra otras aplicaciones que usen la cámara/micrófono y permite ambos dispositivos cuando el navegador lo solicite. Si un equipo no tiene cámara, prueba audio: el error `Requested device not found` indica un dispositivo ausente/no disponible, no un fallo de señalización.
4. **Inicia la llamada.** En cada dispositivo, abre la misma URL HTTPS, inicia sesión con una cuenta distinta y entra en la conversación del match. Desde un equipo elige audio o vídeo; en el otro acepta la llamada. Comprueba en ambos lados el indicador de conexión, el audio/vídeo bidireccional y que colgar finaliza la sesión.
5. **Diagnostica el resultado.** Si los permisos se conceden pero la conexión no pasa de “Connecting” o falla, repite primero en la misma red y luego con TURN configurado. Revisa la consola y `chrome://webrtc-internals` (Chrome) o `about:webrtc` (Firefox) para determinar si ICE encontró un candidato `relay`; no compartas dumps que incluyan IPs, tokens u otros datos privados. Un test de Socket.IO valida señalización, pero solo esta prueba entre dispositivos confirma el recorrido real de medios.

La disponibilidad de cámara/micrófono, certificado, firewall y TURN depende del entorno de prueba; la suite automatizada no reemplaza esta comprobación manual.

## ✅ Definition of Done

- Un usuario puede completar el flujo registro → verificación → perfil.
- Las búsquedas respetan filtros, privacidad y paginación.
- El match solo aparece cuando el interés es recíproco.
- El chat rechaza usuarios sin permiso incluso si se manipula la petición.
- Hay 500 perfiles de prueba reproducibles.
- La interfaz funciona en móvil y escritorio.
- Los errores tienen respuesta HTTP apropiada y feedback comprensible.
- Las pruebas cubren autenticación, autorización, uploads, consultas y chat.
- La aplicación no expone secretos ni vulnerabilidades conocidas del subject.

## 📚 Recursos

- [OWASP Top 10](https://owasp.org/www-project-top-ten/)
- [MDN Web Docs](https://developer.mozilla.org/)
- [PostgreSQL documentation](https://www.postgresql.org/docs/)
- [test_auto](./test_auto.sh)
- [test_eval](./test_eval.sh)

---

**Una aplicación de citas profesional no optimiza solo el “match”: protege la autonomía, la privacidad y la seguridad de las personas que la usan.**

## 👤 Autor

42 Málaga · **aternero & sternero** · Diciembre 2026

[⬆️ Volver arriba](#-matcha--dating-web-application)
