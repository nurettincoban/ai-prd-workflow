<div align="center">

<a href="https://nurettincoban.github.io/ai-prd-workflow/"><img src=".github/social-preview.png" width="820" alt="AI PRD Workflow: decide qué construir antes de que tu agente lo construya"></a>

# 📋 AI PRD Workflow

**Idea o código existente → PRD verificado → funcionalidades → reglas → RFC ordenados → código revisado y probado**

[![CI](https://github.com/nurettincoban/ai-prd-workflow/actions/workflows/ci.yml/badge.svg)](https://github.com/nurettincoban/ai-prd-workflow/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![GitHub stars](https://img.shields.io/github/stars/nurettincoban/ai-prd-workflow?style=flat&color=orange)](https://github.com/nurettincoban/ai-prd-workflow/stargazers)
[![Claude Code](https://img.shields.io/badge/Claude_Code-plugin-d97757)](#inicio-rápido)
[![Agent Skills](https://img.shields.io/badge/Agent_Skills-Codex%20%C2%B7%20Copilot%20%C2%B7%20Cursor%20%C2%B7%20Gemini%20%C2%B7%20OpenCode%20%C2%B7%20Devin-555555)](#opciones-de-instalación)

**[🌐 Sitio web](https://nurettincoban.github.io/ai-prd-workflow/)** · **[Ver una ejecución real](#lo-que-produjo-una-ejecución)** · **[Inicio rápido](#inicio-rápido)** · **[Cómo funciona](#cómo-funciona)** · **[Por qué](#por-qué-este-flujo-de-trabajo)** · **[Evidencia](#evidencia)** · **[Opciones de instalación](#opciones-de-instalación)**

[English](README.md) · [简体中文](README.zh-CN.md) · [Türkçe](README.tr.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · Español

</div>

> [!NOTE]
> Esta traducción puede ir por detrás del README en inglés; si difieren, manda la [versión en inglés](README.md).

---

Los agentes de programación con IA escriben buen código. Se les da peor decidir qué construir, recordar las decisiones de ayer y darse cuenta de que dos documentos se contradicen. Este flujo de trabajo se encarga de esa parte: lleva una idea —o una base de código que ya existe— a una especificación de producto (PRD) revisada, funcionalidades priorizadas, reglas del proyecto y pequeñas especificaciones de implementación (RFC) en orden de dependencias. Después los implementa y los revisa uno a uno.

Cada paso escribe un archivo markdown que lee el siguiente, así que las decisiones sobreviven a la sesión de chat. Un script comprueba que los archivos siguen siendo coherentes entre sí. Sin CLI que aprender, sin framework que adoptar, sin dependencia de ninguna herramienta: los comandos son prompts normales, instalados como skills para Claude Code, Codex, Copilot, Cursor, Gemini CLI, OpenCode y Devin.

## Cuando la especificación cambia después de escribir el código

Alguien cambia una línea del PRD: volver a marcar como hecha una tarea terminada antes estaba permitido y ahora es un error. Nada se rompe. Todos los ID siguen existiendo, las pruebas siguen pasando y el código hace ahora lo contrario de lo que dice la especificación. El siguiente agente se cree el primer archivo que abra.

Un prompt no puede arreglar esto, así que lo hace un script. `trace-check.py` registra en qué texto se basó cada documento, en un `trace-lock.json` que se guarda en el repositorio. Cuando el texto cambia, todo lo construido sobre el anterior falla la comprobación hasta que alguien lo relee:

```
FAIL  FR-3 was reworded after CLI-3, F8 were written against it -- reread, fix what no longer holds, then --accept CLI-3:FR-3 F8:FR-3
        was: ... that id as done. It is not an error to mark an already-done ...
        now: ... that id as done. It is an error to mark an already-done ...
        built on those: CODE-003, RFC-003, TESTS-003
```

`CODE-003` es el código escrito a partir de RFC-003. Si sus pruebas llevan la etiqueta del criterio que demuestran (`RFC-003#7`), un criterio modificado indica también qué pruebas hay que revisar. Pruébalo con el ejemplo terminado. Solo necesita Python, sin modelo ni clave de API:

```bash
git clone https://github.com/nurettincoban/ai-prd-workflow.git
cp -r ai-prd-workflow/examples/todo-cli td && cd td
python3 ../ai-prd-workflow/scripts/trace-check.py . --accept    # registra el proyecto tal como está
sed -i.bak 's/It is not an error to mark/It is an error to mark/' PRD.md
python3 ../ai-prd-workflow/scripts/trace-check.py .             # muestra hasta dónde llega el cambio
```

La segunda ejecución informa además de un problema que no pusimos nosotros: un criterio de RFC-006 que el plan de pruebas del ejemplo pasó por alto.

- **En tu agente:** los comandos ejecutan la comprobación, registran lo que escriben y tienen la instrucción de aceptar un cambio solo después de releer. `--impact FR-3` enumera todo lo que depende de un requisito *antes* de cambiarlo, y `/manage-changes` parte de esa lista.
- **En CI:** un solo paso hace fallar el pull request que cambia la especificación y olvida el resto.

```yaml
# .github/workflows/spec.yml
on: pull_request
jobs:
  spec:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - uses: nurettincoban/ai-prd-workflow@main   # o fija un commit
```

La idea viene de las herramientas de requisitos para software crítico, donde se llama *suspect link* ([Doorstop](https://doorstop.readthedocs.io/en/v3.1/cli/validation.html) la tiene). El script ve que el texto ha cambiado, no si el cambio importa: eso lo decidís tú o tu agente.

## Lo que produjo una ejecución

Tomamos la especificación de un pequeño acortador de URL que habían producido nuestros propios prompts de la v2.0. Parece terminada. Ejecutamos sobre ella los comandos, y tres de las cosas que detectaron antes de que existiera código fueron:

| Lo que había | Lo que hizo el flujo de trabajo |
|---|---|
| «Redirigir la URL corta a la URL original mediante HTTP 301» | `/verify-prd`: los navegadores guardan en caché un 301, así que los clics repetidos nunca se cuentan y los enlaces borrados siguen redirigiendo. La especificación corregida redirige con 302, y [RFC-003](examples/url-shortener/after/RFCs/RFC-003-Redirect-and-Click-Recording.md) prueba «nunca 301». |
| Sin cuentas de usuario, y cualquiera puede «borrar una URL corta» | `/verify-prd`: cualquiera puede borrar el enlace de cualquiera. No había nadie para decidir, así que escribió la solución que proponía como una pregunta abierta marcada **(assumption)** (supuesto), no como una decisión. |
| [RFC-002](examples/url-shortener/before/RFCs/RFC-002-Click-Analytics.md) afirma cubrir las funcionalidades F5, F6 y F11 | `/workflow-status`: sus criterios de aceptación solo prueban la API, así que nada obligaba a nadie a construir la página de analítica y el gráfico que esas funcionalidades exigen. Todos los ID estaban citados, así que un script no podía verlo. |

**10 de 10** problemas que habíamos listado a mano, encontrados por `/verify-prd` sin ver la lista. (Un agente normal al que se pidió revisar el mismo PRD también los encontró: [resultados de la evaluación](evals/README.md#results).) **11 de 13** problemas entre documentos, encontrados por el `/workflow-status` actual en cada una de tres ejecuciones, calificadas a ciegas. El prompt de la 3.1.0 encontró 8, 9 y 8, y las nuevas comprobaciones se escribieron a partir de lo que se le escapó en este mismo plan, así que [léelo como una comprobación de regresión](examples/url-shortener/workflow-status-reruns/GRADING.md), no como una puntuación sobre datos no vistos. **12 RFC** y **203 pruebas planificadas**, generados por los comandos de la 3.1.0, y cada RFC leído en frío por un segundo modelo, con los lectores lanzados a mano. Alrededor de una hora de tiempo de agente con Claude Opus 5.5, y nadie respondió a las preguntas de los comandos. **[Explora la ejecución completa →](examples/url-shortener/)**

## Inicio rápido

En Claude Code, instala el plugin:

```
/plugin marketplace add nurettincoban/ai-prd-workflow
/plugin install prd-workflow@ai-prd-workflow
```

> [!IMPORTANT]
> Reinicia Claude Code ahora. Una sesión que ya está en marcha no ve las skills nuevas, así que el primer comando falla con `Unknown skill`: parece una instalación rota, pero solo es una sesión antigua.

Después, empieza la entrevista. Dura unos diez minutos, y en unos pocos más `/verify-prd` te dirá si esto es para ti:

```
/prd-workflow:create-prd
/prd-workflow:verify-prd
```

<details>
<summary><b>Codex, GitHub Copilot, Cursor, Gemini CLI, OpenCode, Devin o cualquier asistente de chat</b></summary>

Instala las skills en tu proyecto:

```bash
cd your-project
curl -fsSL https://raw.githubusercontent.com/nurettincoban/ai-prd-workflow/main/install.sh | bash -s -- .
```

Reinicia tu herramienta después de instalar, por la misma razón. En Codex, escribe `$create-prd` en lugar de `/create-prd`. En un asistente de chat (ChatGPT, Claude.ai, …), copia un prompt de la [tabla de comandos](#cómo-funciona) y pégalo.

</details>

La secuencia completa, con los nombres cortos que `install.sh` da a los comandos. Con el plugin, cada uno lleva el prefijo: `/prd-workflow:extract-features`.

```
/create-prd          # entrevista → PRD.md   (¿ya hay código? usa /document-existing)
/verify-prd          # huecos y contradicciones → PRD.md mejorado + PRD-REVIEW.md
/extract-features    # → FEATURES.md
/generate-rules      # → RULES.md
/generate-rfcs       # → RFCs/ + RFCS.md, en orden de dependencias
/test-strategy       # → TEST-STRATEGY.md, antes de escribir ninguna prueba
/implement-rfc 001   # plan → tu aprobación → código → prueba de que funciona
/review-rfc 001      # revisión en un contexto nuevo → reviews/REVIEW-RFC-001.md
```

Ejecuta `/workflow-status` cuando no sepas qué viene después, y `/manage-changes` cuando cambien los requisitos.

**No todos los proyectos necesitan todos los pasos.** La entrevista registra el tamaño del proyecto, y los comandos que escriben documentos tienen instrucciones de ajustarse a él: unas diez reglas y de uno a tres RFC para una herramienta de fin de semana. Todavía ningún ejemplo lo muestra: las reglas y los RFC de la ejecución de todo-cli se escribieron antes de este cambio, y muestra lo que pasa sin él (56 reglas para 478 líneas). Para añadir una funcionalidad a una base de código que ya tienes, ejecuta `/document-existing` una vez, después `/manage-changes` para la funcionalidad, `/generate-rfcs` (amplía el plan existente) e `/implement-rfc`. `/test-strategy` es opcional cuando los criterios del RFC ya dicen cómo probarlos.

**O pruébalo con el ejemplo.** La carpeta `before/` parece completa, y no lo está. Cópiala, para que el original quede para comparar:

```bash
git clone https://github.com/nurettincoban/ai-prd-workflow.git
cp -r ai-prd-workflow/examples/url-shortener/before linksnip
ai-prd-workflow/install.sh linksnip
```

Abre `linksnip` en tu herramienta de IA, ejecuta `/workflow-status` o `/verify-prd` (`install.sh` instala skills de proyecto, así que no hay prefijo) y compara el resultado con [los problemas que encontramos a mano](examples/url-shortener/README.md) y con lo que produjo [nuestra ejecución](examples/url-shortener/after/).

## Cómo funciona

```mermaid
flowchart TB
    subgraph define ["1 · Definir qué construir"]
        direction LR
        idea([💡 Idea nueva]) --> create["/create-prd"] --> verify["/verify-prd"]
        code([🗂️ Código existente]) --> document["/document-existing"] --> verify
    end
    subgraph plan ["2 · Planificar cómo construirlo"]
        direction LR
        features["/extract-features"] --> rules["/generate-rules"] --> rfcs["/generate-rfcs"] --> tests["/test-strategy"]
    end
    subgraph build ["3 · Construir, un RFC cada vez"]
        direction LR
        implement["/implement-rfc"] --> review["/review-rfc"]
        review -.->|siguiente RFC| implement
    end
    subgraph anytime ["En cualquier momento"]
        direction LR
        changes["/manage-changes"] ~~~ status["/workflow-status"]
    end
    define --> plan --> build
    build ~~~ anytime
```

| Comando | Qué hace | Escribe | Prompt |
|---|---|---|---|
| `/create-prd` | Te entrevista sobre la idea, con pocas preguntas cada vez | `PRD.md` | [ver](interactive-prd-creation-prompt.md) |
| `/document-existing` | Lee una base de código existente y luego pregunta lo que el código no puede decirle | `PRD.md`, `FEATURES.md`, `RULES.md` | [ver](document-existing-prompt.md) |
| `/verify-prd` | Encuentra huecos, contradicciones y requisitos que no se pueden construir tal como están escritos | `PRD.md`, `PRD-REVIEW.md` | [ver](prd-comprehensive-verification-prompt.md) |
| `/extract-features` | Convierte los requisitos en funcionalidades con ID permanentes y prioridades MoSCoW | `FEATURES.md` | [ver](prd-to-features-prompt.md) |
| `/generate-rules` | Fija los estándares que el agente debe seguir, con versiones de dependencias comprobadas en el registro | `RULES.md` | [ver](prd-to-rules-prompt.md) |
| `/generate-rfcs` | Divide el trabajo en RFC pequeños en orden de dependencias y luego hace que un lector nuevo revise cada uno en busca de huecos | `RFCs/`, `RFCS.md` | [ver](prd-to-rfcs-prompt.md) |
| `/test-strategy` | Planifica las pruebas de cada RFC antes de escribirlas | `TEST-STRATEGY.md` | [ver](testing-strategy-prompt.md) |
| `/implement-rfc <id>` | Planifica, espera tu aprobación, escribe el código y luego ejecuta la compilación y las pruebas para demostrar cada criterio | código, estado del RFC | [ver](implementation-prompt-template.md) |
| `/review-rfc <id>` | Revisa el código frente al RFC, las reglas y el plan de pruebas, en un contexto nuevo | `reviews/` | [ver](code-review-prompt.md) |
| `/manage-changes` | Contrasta un cambio con las decisiones y reglas anteriores, y después actualiza juntos todos los archivos afectados | `changes/` | [ver](prd-change-management-prompt.md) |
| `/workflow-status` | Informa de lo que está hecho, lo que se ha desviado y qué hacer después | — | [ver](workflow-status-prompt.md) |

Unas pocas reglas lo mantienen todo unido:

- **Planifica, aprueba y después programa.** `/implement-rfc` se detiene tras el plan y espera tu respuesta.
- **Revisa con ojos nuevos.** `/review-rfc` no revisa código escrito en la misma conversación. En Claude Code se ejecuta automáticamente en un contexto aparte.
- **Los ID nunca cambian.** Requisitos, funcionalidades, reglas y RFC se citan entre sí por ID. [`scripts/trace-check.py`](scripts/trace-check.py) falla cuando una cita se rompe o una funcionalidad Must-have no tiene RFC, y los comandos lo ejecutan por ti.
- **Cuando los archivos no coinciden,** `PRD.md` prevalece sobre `FEATURES.md`, este sobre `RULES.md` y, por último, sobre los RFC. Los comandos indican qué archivo siguieron y marcan el otro para corregirlo.

## Por qué este flujo de trabajo

Tu agente de programación probablemente tenga un modo de planificación. Un modo de planificación planifica una tarea. Este flujo de trabajo planifica el producto:

| Modo de planificación integrado | Este flujo de trabajo |
|---|---|
| Planifica una tarea: «¿cómo construyo esto?» | Planifica el producto: qué construimos, para quién y qué queda fuera del alcance |
| El plan desaparece con la sesión | El PRD, las funcionalidades, las reglas y los RFC permanecen: entre sesiones, modelos, herramientas y compañeros de equipo |
| Toma tu petición al pie de la letra | Primero te entrevista, para que las decisiones queden por escrito antes de que exista código |
| Revisa el código según «parece correcto» | Revisa frente a criterios de aceptación escritos y contrasta los archivos entre sí |

Ambos se complementan: `/generate-rfcs` decide cuál es la siguiente pieza de trabajo y `/implement-rfc` le entrega al planificador de tu agente una tarea pequeña y bien definida.

**Úsalo para** proyectos de varias semanas y cualquier cosa seria que construyas con IA, donde el crecimiento descontrolado del alcance y las decisiones olvidadas hacen más daño que la calidad del código. **No hace falta para** un arreglo de una línea.

Si conoces el desarrollo guiado por especificaciones (spec-driven development: GitHub Spec Kit, Amazon Kiro), esta es la misma idea, con los RFC como unidad de trabajo, sin CLI ni framework que adoptar, y con un script que contrasta los documentos entre sí. Está guiado por RFC desde [marzo de 2025](https://github.com/nurettincoban/ai-prd-workflow/commit/0993e28).

## Evidencia

Todo lo que en esta sección se puede comprobar, lo puedes comprobar aquí:

- **[El ejemplo url-shortener](examples/url-shortener/)**: la especificación v2.0, los problemas que encontramos en ella a mano y una ejecución completa de los comandos de la 3.1.0 sobre ella (los prompts han cambiado desde entonces; el ejemplo explica cómo). Ejecuciones en un contexto nuevo, que nunca vieron nuestra lista, encontraron 10 de 10 problemas del PRD (`/verify-prd`) y 11 de 13 problemas entre documentos en tres de tres ejecuciones de `/workflow-status`, además de varios que se nos habían escapado. Las lecturas en frío de un segundo modelo, lanzadas a mano en este ejemplo, encontraron más de 150 puntos en los que los RFC generados habrían obligado a quien los implementara a adivinar; los [informes](examples/url-shortener/cold-reads/) también están ahí. Salvo las tres ejecuciones de `/workflow-status`, son ejecuciones únicas de un solo modelo.
- **[El ejemplo todo-cli](examples/todo-cli/)**: una idea de diez líneas para una lista de tareas en la terminal, llevada hasta código revisado y 91 pruebas que pasan, con cada paso en Claude Sonnet 5.5 y sin nadie que respondiera preguntas. Muestra qué devolvieron las revisiones y por qué, la única decisión que la ejecución tomó en nombre del usuario, y el informe de errores de un crítico externo llevado a través de `/manage-changes`: los errores volvieron a sus RFC, y los cuatro cambios sobre lo que debería hacer `td` esperan al usuario.
- **[La batería de evaluaciones](evals/)**: ejecuta las mismas comprobaciones con y sin el flujo de trabajo, con tu propia cuenta, para que puedas medir la diferencia tú mismo. Califica los diez problemas del PRD y siete de los trece entre documentos: los que una expresión regular puede reconocer de forma fiable. [Nuestra ejecución](evals/README.md#results) no encontró diferencia en la revisión del PRD ni en la conservación de los ID, porque un agente normal lo hizo igual de bien. Sí encontró una pequeña en la comprobación entre documentos, 0.81 frente a 0.71 en tres ejecuciones cada una.

<p align="center">
  <img src=".github/demo-workflow-status.svg" width="860" alt="/workflow-status auditando el ejemplo v2.0: la comprobación de trazabilidad falla porque F7 no tiene RFC y falta RFCS.md; después, al contrastar los documentos entre sí, encuentra 20 incoherencias, como que ningún RFC construye la interfaz o que la caché de HTTP 301 estropea el conteo de clics">
</p>
<p align="center"><sub>Repetición resumida de una ejecución real de <code>/workflow-status</code> sobre el ejemplo v2.0. <a href="examples/url-shortener/workflow-status-on-before.md">Informe completo</a></sub></p>

Cada paso mira el proyecto desde un ángulo distinto, y cada uno detecta problemas que los demás no pueden ver. Lo vimos al construir de principio a fin una biblioteca de TypeScript con este flujo de trabajo. Esa biblioteca no es pública, así que toma esta tabla como un informe de campo, no como una prueba:

| Paso | Qué detectó | Por qué solo este paso lo detectó |
|---|---|---|
| `/verify-prd` | Una función que contradecía la propia convención del PRD; un espacio de color sin especificar; una dependencia de renderizado oculta | Comparó la especificación con la implementación de referencia |
| Casos límite del RFC | Que la versión fijada de TypeScript rompería la compilación; un error de aliasing al clonar | Razonó sobre código que todavía no existía |
| `/review-rfc` | Una fuga de geometría en una ruta de error; entradas `NaN` sin validar | Los 17 criterios de aceptación ya se cumplían |
| `/test-strategy` | Nunca se comprobó que las normales fueran finitas, así que la geometría degenerada se renderizaba en negro mientras todas las pruebas pasaban | Pregunta qué pruebas deberían existir, no cuáles existen |
| `/workflow-status` | Dos archivos obligatorios que nunca se crearon, mientras su RFC figuraba como terminado | Contrastó lo afirmado con los archivos del disco |
| CI a partir de un RFC | Un rango de peer dependency incorrecto: las pruebas fallaban en tres versiones publicadas | Ejecutó las pruebas contra cada versión |
| Revisión de un lector nuevo | Un RFC que se contradecía; un criterio que solo podía cumplirse por suerte | El autor los había pasado por alto una y otra vez |

El resultado más llamativo: antes de que existiera una sola línea de código, la sección de casos límite de un RFC predijo que un plugin de compilación aún no admitiría TypeScript 7, e indicó la versión a la que volver. Fue exactamente lo que pasó. La comprobación de tipos pasó en todo momento, así que solo ejecutar la compilación lo reveló.

Los ID también se mantuvieron. Cuando el PRD cambió a mitad del proyecto, un agente nuevo volvió a ejecutar `/extract-features` y añadió las funcionalidades nuevas al final en lugar de renumerar, sin que nadie se lo pidiera, porque los RFC citaban las funcionalidades por número.

## Opciones de instalación

`install.sh` coloca las skills donde cada herramienta las busca:

| Herramienta | Carpeta | Ejecutar un comando |
|---|---|---|
| Claude Code | `.claude/skills/` o el plugin | `/create-prd` (plugin: `/prd-workflow:create-prd`) |
| GitHub Copilot (VS Code, CLI) | `.agents/skills/` | `/create-prd` |
| Cursor | `.agents/skills/` | `/create-prd`, desde el menú `/` |
| Gemini CLI | `.agents/skills/` | `/create-prd` |
| OpenCode | `.agents/skills/` | `/create-prd` |
| Devin | `.agents/skills/` | `/create-prd` |
| Codex | `.agents/skills/` | `$create-prd`, o elígelo en `/skills` |

Desde un clon de este repositorio:

```bash
./install.sh /path/to/your/project            # ambas carpetas (por defecto)
./install.sh /path/to/your/project --claude   # solo Claude Code
./install.sh /path/to/your/project --agents   # solo las demás herramientas
```

- `install.sh` nunca sobrescribe una skill que hayas editado. `--force` la reemplaza tras guardar una copia de seguridad.
- `--ref <tag>` instala una [versión etiquetada](https://github.com/nurettincoban/ai-prd-workflow/tags) concreta; en la línea de curl, sustituye `main` por la misma etiqueta: `…/ai-prd-workflow/<tag>/install.sh | bash -s -- . --ref <tag>`.
- ¿Actualizas desde la v2? Añade `--remove-legacy` para mover los archivos de comandos antiguos a una carpeta de copia de seguridad.
- Necesita `bash`, y `python3` para la comprobación de trazabilidad. Los comandos escriben `PRD.md`, `FEATURES.md`, `RULES.md`, `RFCS.md`, `RFCs/` y `reviews/` en la raíz del proyecto; súbelos al repositorio junto con tu código. Para desinstalar, borra las carpetas de skills que creó `install.sh`.
- ¿Prefieres copiar y pegar? `./copy-prompt.sh --list` muestra los prompts y `./copy-prompt.sh <file>` copia uno al portapapeles.

## Consejos

- **Responde a las preguntas.** Los comandos de entrevista funcionan mejor con tus decisiones reales que con las suposiciones del agente.
- **Lee cada archivo antes de seguir.** Corregir un PRD lleva minutos; corregir código construido sobre un PRD equivocado lleva días.
- **Mantén las reglas en el contexto.** Referencia `RULES.md` desde la configuración de tu agente (`CLAUDE.md`, `AGENTS.md` o `.cursor/rules/`). `/generate-rules` sugiere cómo.
- **Trabaja en paralelo si puedes.** Un RFC puede empezar en cuanto terminan sus predecesores declarados. Si trabajas solo, basta con seguir los números.

## Contribuir

Consulta [CONTRIBUTING.md](CONTRIBUTING.md). Los archivos de prompts de la raíz son la fuente; todo lo demás se genera a partir de ellos o se comprueba contra ellos.

## Agradecimientos

Gracias a [Anthropic](https://www.anthropic.com) por apoyar este proyecto y darle la bienvenida en su programa de código abierto.

## Licencia

MIT: consulta [LICENSE](LICENSE).

---

<p align="center">Si este flujo de trabajo te ha evitado construir lo que no era, una ⭐ ayuda a que otros lo encuentren.</p>
