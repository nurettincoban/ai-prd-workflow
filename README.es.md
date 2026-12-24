<div align="center">

<a href="https://nurettincoban.github.io/ai-prd-workflow/"><img src=".github/social-preview.png" width="820" alt="AI PRD Workflow, un lockfile para tu especificación: la comprobación falla porque el requisito FR-3 se reformuló después de que se escribieran sobre él una regla, una funcionalidad y el código"></a>

# AI PRD Workflow

**Un lockfile para tu especificación. Un script de Python hace fallar la CI cuando se reformula un requisito sobre el que ya se construyó algo.<br>Además, los prompts que escriben esa especificación con tu agente.**

[![CI](https://github.com/nurettincoban/ai-prd-workflow/actions/workflows/ci.yml/badge.svg)](https://github.com/nurettincoban/ai-prd-workflow/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![GitHub stars](https://img.shields.io/github/stars/nurettincoban/ai-prd-workflow?style=flat&color=orange)](https://github.com/nurettincoban/ai-prd-workflow/stargazers)

**[Úsalo con tu propia especificación](#usa-la-comprobación-con-documentos-que-hayas-escrito-tú)** · **[Añádelo a la CI](#en-ci)** · **[Instala los prompts](#instala-los-prompts)** · **[Una ejecución completa](examples/cronnext/)** · **[Comparación con Spec Kit y otros](#comparación)** · **[Evidencia y límites](#evidencia-y-límites)**

[English](README.md) · [简体中文](README.zh-CN.md) · [Türkçe](README.tr.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · Español

</div>

> [!NOTE]
> Esta traducción puede ir por detrás del README en inglés; si difieren, manda la [versión en inglés](README.md).

Tu agente construyó el código a partir de los requisitos. Después alguien cambió una frase de los requisitos. Todos los enlaces siguen resolviendo, las pruebas siguen pasando y el código hace ahora lo contrario de lo que dice la especificación. El siguiente agente se cree el primer archivo que abra.

Este repositorio hace fallar la compilación hasta que alguien haya releído lo que se construyó sobre esa frase:

```
FAIL  FR-3 in PRD.md was reworded after CLI-3 (rule), F8 (feature), NAME-2 (rule) were written against it
        was: ... that id as done. It is not an error to mark an already-done ...
        now: ... that id as done. It is an error to mark an already-done ...
        built on those: RFC-002 with its test plan and code, RFC-003 with its test plan and code, RFC-004 with its test plan and code
        reread each, fix what no longer holds, then: --accept CLI-3:FR-3 F8:FR-3 NAME-2:FR-3
```

Pruébalo ahora. Necesita Python y nada más: sin instalación, sin modelo, sin clave de API.

```bash
git clone https://github.com/nurettincoban/ai-prd-workflow.git
cp -r ai-prd-workflow/examples/todo-cli td && cd td
python3 ../ai-prd-workflow/scripts/trace-check.py . --accept    # registra el proyecto tal como está
sed -i.bak 's/It is not an error to mark/It is an error to mark/' PRD.md
python3 ../ai-prd-workflow/scripts/trace-check.py .             # muestra hasta dónde llega el cambio
```

Imprime dos fallos. El primero es uno que nadie puso a propósito: al plan de pruebas del ejemplo se le escapó un criterio. El segundo es tu cambio, como se muestra arriba.

¿Todavía no tienes especificación? [Empieza por los prompts](#instala-los-prompts); la comprobación viene con ellos.

**Qué obtienes**

- **Un script y una GitHub Action.** [`trace-check.py`](scripts/trace-check.py) comprueba que los documentos de planificación concuerdan entre sí y que ninguno se reformuló después de que se construyera algo sobre él. Solo biblioteca estándar, sin tokens, la misma respuesta cada vez.
- **Once prompts en markdown plano**, instalados como skills para Claude Code, Codex, Copilot, Cursor, Gemini CLI, OpenCode y Devin. Llevan una idea, o una base de código que ya tengas, a requisitos (`PRD.md`, un documento de requisitos de producto), funcionalidades, reglas, RFC (una especificación breve por cada pieza de trabajo), código y una revisión, y dan a todo los ID permanentes que el script comprueba.

**Lo que no es:** un revisor más listo. En [nuestras propias ejecuciones](evals/README.md), un agente normal al que se pidió revisar una especificación, o buscar desviaciones, lo hizo igual de bien que uno con estos prompts. Los prompts merecen la instalación por una cosa: escriben documentos con ID estables, que la comprobación necesita. La comprobación merece la pena porque se ejecuta cuando a nadie se le ocurre preguntar.

## Cómo funciona la comprobación

`trace-check.py --accept` escribe `trace-lock.json`, que guardas en el repositorio. Contiene la redacción de cada requisito, regla, funcionalidad y criterio de aceptación sobre el que se escribió otra cosa. Cuando uno cambia, todo lo escrito sobre la redacción anterior falla hasta que alguien lo haya releído y haya aceptado la nueva, elemento por elemento. El formato no cuenta como cambio, ni tampoco las columnas de tabla cuyo nombre dice que hacen seguimiento del trabajo, como Status, Owner, Release o Tested ([la lista completa](CONTRIBUTING.md#what-the-check-ignores)); una columna Notes sí cuenta.

- **Sigue el cambio hasta las pruebas.** Etiqueta una prueba con el criterio que demuestra (`RFC-003#7`), y un criterio reformulado nombra los archivos de pruebas que hay que revisar. (El ejemplo todo-cli es anterior a estas etiquetas, así que la ejecución de arriba se detiene en el plan de pruebas.)
- **Pregunta antes de editar.** `--impact FR-3` enumera todo lo que se apoya en un requisito.
- **También comprueba lo habitual.** Citas de ID que no existen, funcionalidades Must-have que ningún RFC cubre, RFC que dependen de otros posteriores, criterios sin una prueba planificada, un RFC marcado como Reviewed cuya última revisión falló.

**Lo que no puede ver.** Compara la redacción, no el significado: tú o tu agente decidís si un cambio importa. Tampoco lee tu código. Toma «construido» del Status en `RFCS.md`, y solo conoce una prueba por su etiqueta. La idea viene de las herramientas de requisitos para software crítico, como [Doorstop](https://doorstop.readthedocs.io/), que lo llaman *suspect link*.

### Usa la comprobación con documentos que hayas escrito tú

No necesitas los prompts. Lo mínimo que puede seguir son tres archivos: requisitos con ID, una tarea que nombre los requisitos que construye y una lista que diga qué tareas están construidas.

```markdown
<!-- PRD.md -->
- **FR-1**: An invoice can be exported as CSV.

<!-- RFCs/RFC-001-export.md -->
**Requirements**: FR-1

## Acceptance criteria

1. The export has one row per line item

<!-- RFCS.md -->
| RFC | Status |
|---|---|
| RFC-001 | Implemented |
```

Copia [`trace-check.py`](scripts/trace-check.py) en el proyecto, ejecútalo una vez con `--accept` y guarda `trace-lock.json` en el repositorio. A partir de entonces, cambiar CSV por XLSX falla hasta que alguien haya releído RFC-001 y lo haya aceptado con `--accept RFC-001:FR-1`.

Lo que necesita, y avisa cuando falta: requisitos numerados `FR-`, `NFR-`, `REQ-` o `US-` (`REQ-AUTH-001` y `FR-2.1` también sirven); para cada tarea, los requisitos que construye (o `none`) y una sección `## Acceptance criteria`, numerada si una prueba debe poder nombrar un criterio; y un Status. Un Status que no conoce cuenta como construido. El texto sin número de la sección de criterios también se sigue, con el nombre `rest`. Si no se puede seguir una tarea construida, la comprobación falla; pasar en silencio parecería una aprobación. Si tus documentos no se parecen en nada a esto, es más rápido usar otra herramienta que forzarlos.

### En CI

```yaml
# .github/workflows/spec.yml
on: pull_request
jobs:
  spec:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - uses: nurettincoban/ai-prd-workflow@v3.3.0   # o fija un commit
```

Un pull request que cambia un requisito y olvida el resto falla. Uno que borra el archivo de bloqueo, o entradas de él, falla también. Un agente puede aceptar sin releer, y ningún script puede saberlo. Por eso el resumen del job enumera lo que el pull request aceptó, con la redacción antigua junto a la nueva, donde una persona lo ve:

```
Accepted since main. Whoever reviews this should agree that each was reread:
NOTE  FR-3, accepted for CLI-3, F8, NAME-2
        was: ... that id as done. It is not an error to mark an already-done ...
        now: ... that id as done. It is an error to mark an already-done ...
```

- **Guarda primero `trace-lock.json` en el repositorio.** Sin él, la comprobación sigue encontrando referencias rotas, pero ninguna reformulación, y lo dice. Una vez que está, un pull request que añade un documento o termina una tarea sin registrarlo también falla, como con cualquier archivo de bloqueo.
- **Solo protege los pull requests.** Un push directo puede reemplazar el archivo de bloqueo sin que nadie lo vea, así que protege la rama.
- **¿Los documentos están en una subcarpeta?** Pon `path: docs` bajo `with:`, y `tests: tests` (desde la raíz del repositorio) para que encuentre las etiquetas.
- **Dos ramas que añaden trabajo suelen entrar en conflicto en el archivo de bloqueo.** Fusiona como siempre y después ejecuta `--accept` sin ID: une lo que ambas registraron y no acepta nada nuevo.

## Comparación

Lo que decía la documentación de cada herramienta en diciembre de 2026:

| | Contrasta los documentos entre sí | Detecta un requisito reformulado después de construir el código | Se ejecuta en CI sin un modelo |
|---|---|---|---|
| [Spec Kit](https://github.com/github/spec-kit) | sí: [`/speckit-analyze`](https://github.com/github/spec-kit/blob/main/templates/commands/analyze.md), un comando de agente | un comando de agente, [`/speckit-converge`](https://github.com/github/spec-kit/blob/main/templates/commands/converge.md), compara el código con la especificación tal como está ahora; "does **not** track changes" (**no** hace seguimiento de los cambios) | no se describe |
| [Kiro](https://kiro.dev/docs/specs/best-practices/) | no hay comprobación: le pides que actualice el diseño y luego sincronice las tareas | no es automático | no se describe |
| `git diff` con una regla CODEOWNERS sobre la especificación | no | una persona ve el cambio; nada nombra lo que se construyó sobre él, y nada queda abierto tras la fusión | sí |
| [Coherence](https://github.com/fireharp/coherence), [spec-drift](https://docs.rs/crate/spec-drift/0.2.0) | código frente a documentación: enlaces, símbolos, comandos, ejemplos | no para un requisito concreto | sí |
| [OpenFastTrace](https://github.com/itsallcode/openfasttrace/blob/main/doc/user_guide.md) | sí, por ID, hasta las etiquetas en el código fuente | sí, una vez que el autor sube a mano el número de revisión | sí |
| [Doorstop](https://github.com/doorstop-dev/doorstop/blob/develop/docs/cli/validation.md) | sí, por ID, para requisitos guardados uno por archivo | sí: la misma idea, hecha para software certificado. [Requiem](https://danieleades.github.io/requiem/maintaining/fingerprints.html) es una herramienta más joven del mismo tipo | sí |
| **Esta** | sí, por ID | **sí, por requisito y por criterio; nombra las tareas construidas y las pruebas etiquetadas que hay que releer** | **sí** |

Spec Kit y Kiro se usan muchísimo más, y Kiro está integrado en un editor. Si quieres un agente que planifique bien y nunca editas una especificación después de construir, usa esas. Esta comprobación no lee las carpetas `specs/` de Spec Kit; los documentos tienen que parecerse a los tres archivos de arriba. Si escribes requisitos para una auditoría, o no te importa tener un archivo por requisito, usa Doorstop. Esto es para el caso intermedio: unos pocos archivos markdown corrientes a partir de los cuales construye un agente y que no dejan de cambiar.

## Evidencia y límites

- **La comprobación lee correctamente los dos proyectos de ejemplo más grandes.** En ellos, 521 líneas tienen algo más escrito sobre ellas. [`measure-drift.py`](scripts/measure-drift.py) reformula cada una por turno, y las 521 quedan señaladas. Cambiarles solo el formato no señala ninguna. La CI repite esto en cada push. [`fuzz-trace-check.py`](scripts/fuzz-trace-check.py) hace lo mismo con pequeños proyectos generados, escritos en muchos estilos. Ambos demuestran que el analizador lee ese tipo de documentos, no con qué frecuencia se desvían los proyectos reales.
- **No hace que un agente encuentre mejor las desviaciones.** En [18 ejecuciones](evals/README.md#does-the-drift-check-help-an-agent), los agentes a los que se pidió buscar encontraron los requisitos cambiados con ella o sin ella. En uno de los dos proyectos, dos de tres ejecuciones con ella lo hicieron peor, 7 de 8 frente a 8 de 8, porque se fiaron de su silencio.
- **Los prompts de revisión no superan a un agente normal.** [Nuestra evaluación](evals/README.md#results) no encontró diferencia al revisar un PRD ni al conservar los ID, y sí una pequeña, 0.81 frente a 0.71 en tres ejecuciones cada una, al encontrar contradicciones entre documentos. Esa ejecución usó la versión 3.2.0; el caso que cubre la comprobación de desviaciones [todavía no se ha ejecutado](evals/#running-it).
- **[todo-cli](examples/todo-cli/)** es una idea de diez líneas llevada hasta código revisado y 91 pruebas por Claude Sonnet 5.5, sin nadie que respondiera a sus preguntas. 56 reglas para un programa de 504 líneas es demasiado proceso, y es anterior al ajuste según el tamaño del proyecto.
- **[cronnext](examples/cronnext/)** es una ejecución más pequeña con los prompts actuales, 275 líneas de código y 37 pruebas, en la que un requisito cambió de verdad después de construir el código. Muestra lo que dijo la comprobación y lo que pasó después.
- **[url-shortener](examples/url-shortener/)** es una especificación que parecía terminada, los problemas que tiene y el plan que los comandos hicieron a partir de ella: 12 RFC, sin código.
- **[Un informe de campo](docs/field-report.md)** de una biblioteca privada, que no puedes comprobar.

## Instala los prompts

La comprobación funciona sin ellos. Ellos escriben los documentos por ti. En Claude Code, instala el plugin:

```
/plugin marketplace add nurettincoban/ai-prd-workflow
/plugin install prd-workflow@ai-prd-workflow
```

> [!IMPORTANT]
> Reinicia Claude Code ahora. Una sesión que ya está en marcha no ve las skills nuevas, así que el primer comando falla con `Unknown skill`: parece una instalación rota, pero solo es una sesión antigua.

Después, empieza la entrevista y revisa el resultado:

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

Reinicia tu herramienta después de instalar, por la misma razón. En Codex, escribe `$create-prd` en lugar de `/create-prd`. En un asistente de chat (ChatGPT, Claude.ai, …), copia un prompt de la [tabla de comandos](#los-comandos) y pégalo.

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

**No todos los proyectos necesitan todos los pasos.** La entrevista registra el tamaño del proyecto, y los comandos posteriores se ajustan a él. Para añadir una funcionalidad a código que ya tienes, ejecuta `/document-existing` una vez y después `/manage-changes`, `/generate-rfcs` e `/implement-rfc`. Si ya tienes una especificación, empieza en `/verify-prd`.

## Los comandos

| Comando | Qué hace | Escribe | Prompt |
|---|---|---|---|
| `/create-prd` | Te entrevista sobre la idea, con pocas preguntas cada vez | `PRD.md` | [ver](interactive-prd-creation-prompt.md) |
| `/document-existing` | Lee una base de código existente y luego pregunta lo que el código no puede decirle | `PRD.md`, `FEATURES.md`, `RULES.md` | [ver](document-existing-prompt.md) |
| `/verify-prd` | Encuentra huecos, contradicciones y afirmaciones que no se pueden construir tal como están escritas | `PRD.md`, `PRD-REVIEW.md` | [ver](prd-comprehensive-verification-prompt.md) |
| `/extract-features` | Convierte los requisitos en funcionalidades con ID permanentes y prioridades MoSCoW | `FEATURES.md` | [ver](prd-to-features-prompt.md) |
| `/generate-rules` | Fija los estándares que el agente debe seguir, con versiones de dependencias comprobadas en el registro | `RULES.md` | [ver](prd-to-rules-prompt.md) |
| `/generate-rfcs` | Divide el trabajo en RFC pequeños en orden de dependencias y luego hace que un lector nuevo revise cada uno en busca de huecos | `RFCs/`, `RFCS.md` | [ver](prd-to-rfcs-prompt.md) |
| `/test-strategy` | Planifica las pruebas de cada RFC antes de escribirlas | `TEST-STRATEGY.md` | [ver](testing-strategy-prompt.md) |
| `/implement-rfc <id>` | Planifica, espera tu aprobación, escribe el código y luego ejecuta la compilación y las pruebas para demostrar cada criterio | código, estado del RFC | [ver](implementation-prompt-template.md) |
| `/review-rfc <id>` | Revisa el código frente al RFC, las reglas y el plan de pruebas, en un contexto nuevo | `reviews/`, estado del RFC | [ver](code-review-prompt.md) |
| `/manage-changes` | Contrasta un cambio con las decisiones y reglas anteriores, y después actualiza juntos todos los documentos afectados | `changes/`, los documentos afectados | [ver](prd-change-management-prompt.md) |
| `/workflow-status` | Informa de lo que está hecho, lo que se ha desviado y qué hacer después | — | [ver](workflow-status-prompt.md) |

`/implement-rfc` se detiene tras el plan y espera tu respuesta, y `/review-rfc` no revisa código escrito en la misma conversación. Cuando los archivos no coinciden, `PRD.md` prevalece sobre `FEATURES.md`, este sobre `RULES.md` y, por último, sobre los RFC. Los comandos indican qué archivo siguieron y marcan el otro para corregirlo.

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

- `install.sh` nunca sobrescribe un `SKILL.md` que hayas editado; `--force` lo reemplaza tras guardar una copia de seguridad. Los `scripts/` incluidos siempre siguen a la versión publicada, porque un `trace-check.py` antiguo no puede leer un archivo de bloqueo más nuevo.
- `--ref <tag>` instala una [versión etiquetada](https://github.com/nurettincoban/ai-prd-workflow/tags) concreta (la comprobación necesita v3.3.0 o posterior); en la línea de curl, sustituye `main` por la misma etiqueta: `…/ai-prd-workflow/<tag>/install.sh | bash -s -- . --ref <tag>`.
- ¿Actualizas desde la v2? Añade `--remove-legacy` para mover los archivos de comandos antiguos a una carpeta de copia de seguridad.
- Necesita `bash`, y `python3` para la comprobación de trazabilidad. Los comandos escriben archivos markdown, las carpetas `RFCs/`, `reviews/`, `changes/` y `cold-reads/`, y `trace-lock.json` en la raíz del proyecto; súbelos al repositorio junto con tu código. Para desinstalar, borra las carpetas de skills que creó `install.sh`.
- ¿Prefieres copiar y pegar? `./copy-prompt.sh --list` muestra los prompts y `./copy-prompt.sh <file>` copia uno al portapapeles.

## Contribuir

Consulta [CONTRIBUTING.md](CONTRIBUTING.md). Los archivos de prompts de la raíz son la fuente; todo lo demás se genera a partir de ellos o se comprueba contra ellos. Gracias a [Anthropic](https://www.anthropic.com) por dar la bienvenida a este proyecto en su programa de código abierto.

MIT, consulta [LICENSE](LICENSE).
