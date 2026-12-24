<div align="center">

<a href="https://nurettincoban.github.io/ai-prd-workflow/"><img src=".github/social-preview.png" width="820" alt="AI PRD Workflow, spec'iniz için bir lockfile: kontrol başarısız oluyor, çünkü FR-3 gereksinimi, ona dayanarak bir kural, bir özellik ve kod yazıldıktan sonra yeniden ifade edildi"></a>

# AI PRD Workflow

**Spec'iniz için bir lockfile. Üzerine bir şey inşa edilmiş bir gereksinimin metni sonradan değiştirildiğinde, tek bir Python betiği CI'ı başarısız kılar.<br>Yanında, böyle bir spec'i ajanınızla birlikte yazan prompt'lar.**

[![CI](https://github.com/nurettincoban/ai-prd-workflow/actions/workflows/ci.yml/badge.svg)](https://github.com/nurettincoban/ai-prd-workflow/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![GitHub stars](https://img.shields.io/github/stars/nurettincoban/ai-prd-workflow?style=flat&color=orange)](https://github.com/nurettincoban/ai-prd-workflow/stargazers)

**[Kendi spec'inizde kullanın](#kontrolü-kendi-yazdığınız-dokümanlarda-kullanın)** · **[CI'a ekleyin](#cida)** · **[Prompt'ları kurun](#promptları-kurun)** · **[Tam bir çalıştırma](examples/cronnext/)** · **[Spec Kit ve diğerleriyle karşılaştırma](#karşılaştırma)** · **[Kanıtlar ve sınırlar](#kanıtlar-ve-sınırlar)**

[English](README.md) · [简体中文](README.zh-CN.md) · Türkçe · [日本語](README.ja.md) · [한국어](README.ko.md) · [Español](README.es.md)

</div>

> [!NOTE]
> Bu çeviri İngilizce README'nin gerisinde kalabilir; bir fark varsa [İngilizce sürüm](README.md) geçerlidir.

Ajanınız kodu gereksinimlerden yola çıkarak yazdı. Sonra biri gereksinimlerdeki tek bir cümleyi değiştirdi. Her bağlantı hâlâ çözümleniyor, testler hâlâ geçiyor ve kod artık spec'in söylediğinin tersini yapıyor. Sıradaki ajan da hangi dosyayı önce açarsa ona inanıyor.

Bu depo, o cümlenin üzerine inşa edilenler biri tarafından yeniden okunana kadar derlemeyi başarısız kılar:

```
FAIL  FR-3 in PRD.md was reworded after CLI-3 (rule), F8 (feature), NAME-2 (rule) were written against it
        was: ... that id as done. It is not an error to mark an already-done ...
        now: ... that id as done. It is an error to mark an already-done ...
        built on those: RFC-002 with its test plan and code, RFC-003 with its test plan and code, RFC-004 with its test plan and code
        reread each, fix what no longer holds, then: --accept CLI-3:FR-3 F8:FR-3 NAME-2:FR-3
```

Hemen deneyin. Python gerekir, başka hiçbir şey gerekmez: kurulum yok, model yok, API anahtarı yok.

```bash
git clone https://github.com/nurettincoban/ai-prd-workflow.git
cp -r ai-prd-workflow/examples/todo-cli td && cd td
python3 ../ai-prd-workflow/scripts/trace-check.py . --accept    # projeyi olduğu gibi kaydet
sed -i.bak 's/It is not an error to mark/It is an error to mark/' PRD.md
python3 ../ai-prd-workflow/scripts/trace-check.py .             # değişikliğin nereye ulaştığını gör
```

İki hata yazdırır. Birincisi kimsenin kasten yerleştirmediği bir hata: örneğin test planı bir kriteri atlamış. İkincisi, yukarıda gösterildiği gibi, sizin yaptığınız değişiklik.

Henüz spec'iniz yok mu? [Prompt'larla başlayın](#promptları-kurun); kontrol onlarla birlikte gelir.

**Elinize ne geçer**

- **Tek bir betik ve bir GitHub Action.** [`trace-check.py`](scripts/trace-check.py), planlama dokümanlarının birbiriyle tutarlı olduğunu ve hiçbirinin, üzerine bir şey inşa edildikten sonra yeniden ifade edilmediğini kontrol eder. Yalnızca standart kütüphane, token harcamaz, her seferinde aynı yanıtı verir.
- **Claude Code, Codex, Copilot, Cursor, Gemini CLI, OpenCode ve Devin için skill olarak kurulan on bir düz markdown prompt'u.** Bir fikri ya da elinizde zaten olan bir kod tabanını gereksinimlere (`PRD.md`, bir ürün gereksinimleri dokümanı), özelliklere, kurallara, RFC'lere (her iş parçası için kısa bir spec), koda ve incelemeye taşır ve her şeye betiğin kontrol ettiği kalıcı ID'ler verir.

**Ne değildir:** daha zeki bir inceleyici. [Kendi çalıştırmalarımızda](evals/README.md), bir spec'i incelemesi ya da sapma araması istenen sade bir ajan, bu prompt'lara sahip olan kadar başarılı oldu. Prompt'ları kurmaya değer kılan tek şey şu: kontrolün ihtiyaç duyduğu, sabit ID'li dokümanlar yazarlar. Kontrolü değerli kılan ise, kimse sormayı akıl etmediğinde de çalışmasıdır.

## Kontrol nasıl çalışır

`trace-check.py --accept`, commit'lediğiniz `trace-lock.json` dosyasını yazar. Bu dosya, başka bir şeyin dayanarak yazıldığı her gereksinimin, kuralın, özelliğin ve kabul kriterinin metnini tutar. Bunlardan biri değiştiğinde, eski metne dayanarak yazılan her şey, biri onu yeniden okuyup yeni metni öğe öğe kabul edene kadar başarısız olur. Biçimlendirme değişiklik sayılmaz; adı işi takip ettiğini söyleyen Status, Owner, Release veya Tested gibi tablo sütunları da sayılmaz ([tam liste](CONTRIBUTING.md#what-the-check-ignores)); bir Notes sütunu ise sayılır.

- **Değişikliği testlere kadar izler.** Bir testi kanıtladığı kriterle etiketleyin (`RFC-003#7`); yeniden ifade edilen bir kriter, tekrar bakılması gereken test dosyalarının adını verir. (todo-cli örneği bu etiketlerden eski olduğu için yukarıdaki çalıştırma test planında durur.)
- **Değiştirmeden önce sorun.** `--impact FR-3`, bir gereksinime dayanan her şeyi listeler.
- **Olağan şeyleri de kontrol eder.** Var olmayan ID'lere yapılan atıflar, hiçbir RFC'nin kapsamadığı Must-have özellikler, sonraki RFC'lere bağımlı RFC'ler, planlanmış testi olmayan kriterler, son incelemesi başarısız olduğu halde Reviewed işaretlenmiş bir RFC.

**Neyi göremez.** Anlamı değil, metni karşılaştırır: bir değişikliğin önemli olup olmadığına siz ya da ajanınız karar verir. Kodunuzu da okumaz. "İnşa edildi" bilgisini `RFCS.md`'deki Status'tan alır ve bir testi yalnızca etiketinden tanır. Fikir, güvenlik açısından kritik yazılımlarda kullanılan [Doorstop](https://doorstop.readthedocs.io/) gibi gereksinim araçlarından alındı; orada buna *suspect link* denir.

### Kontrolü kendi yazdığınız dokümanlarda kullanın

Prompt'lara ihtiyacınız yok. Kontrolün izleyebileceği en az şey üç dosyadır: ID'li gereksinimler, inşa ettiği gereksinimlerin adını veren bir görev ve hangi görevlerin inşa edildiğini söyleyen bir liste.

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

[`trace-check.py`](scripts/trace-check.py) dosyasını projeye kopyalayın, `--accept` ile bir kez çalıştırın ve `trace-lock.json` dosyasını commit'leyin. O andan itibaren CSV'yi XLSX yapmak, biri RFC-001'i yeniden okuyup `--accept RFC-001:FR-1` ile kabul edene kadar başarısız olur.

Neye ihtiyaç duyar (ve eksik olduğunda bunu söyler): `FR-`, `NFR-`, `REQ-` veya `US-` ile numaralandırılmış gereksinimler (`REQ-AUTH-001` ve `FR-2.1` de olur); her görev için inşa ettiği gereksinimler (veya `none`) ve bir `## Acceptance criteria` bölümü (bir testin kriteri adıyla gösterebilmesi gerekiyorsa numaralı); ve bir Status. Tanımadığı bir Status inşa edilmiş sayılır. Kriter bölümündeki numarasız metin de `rest` adı altında izlenir. İnşa edilmiş bir görev izlenemiyorsa kontrol başarısız olur; sessizce geçmek onay gibi görünürdü. Dokümanlarınız buna hiç benzemiyorsa, onları eğip bükmektense başka bir araç kullanmak daha hızlıdır.

### CI'da

```yaml
# .github/workflows/spec.yml
on: pull_request
jobs:
  spec:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - uses: nurettincoban/ai-prd-workflow@v3.3.0   # ya da bir commit'e sabitleyin
```

Bir gereksinimi değiştirip gerisini unutan pull request başarısız olur. Lock dosyasını veya içindeki kayıtları silen de başarısız olur. Bir ajan yeniden okumadan kabul edebilir ve hiçbir betik bunu anlayamaz. Bu yüzden iş özeti (job summary), pull request'in neleri kabul ettiğini, eski metinle yenisi yan yana, bir insanın göreceği yerde listeler:

```
Accepted since main. Whoever reviews this should agree that each was reread:
NOTE  FR-3, accepted for CLI-3, F8, NAME-2
        was: ... that id as done. It is not an error to mark an already-done ...
        now: ... that id as done. It is an error to mark an already-done ...
```

- **Önce `trace-lock.json` dosyasını commit'leyin.** O olmadan kontrol kopuk atıfları yine bulur ama hiçbir metin değişikliğini bulmaz ve bunu söyler. Dosya bir kez oraya girdikten sonra, bir doküman ekleyen ya da bir görevi bitiren ama bunu kaydetmeyen pull request de, her lock dosyasında olduğu gibi, başarısız olur.
- **Yalnızca pull request'leri korur.** Doğrudan push, lock dosyasını kimse görmeden değiştirebilir; bu yüzden dalı koruma altına alın.
- **Dokümanlar bir alt klasörde mi?** `with:` altında `path: docs` ve etiketleri bulabilmesi için `tests: tests` (depo kökünden itibaren) ayarlayın.
- **İkisi de iş ekleyen iki dal genellikle lock dosyasında çakışır.** Her zamanki gibi birleştirin, sonra `--accept`'i ID vermeden çalıştırın: ikisinin kaydettiklerini birleştirir ve yeni hiçbir şeyi kabul etmez.

## Karşılaştırma

Aralık 2026'da her aracın kendi dokümantasyonunun söyledikleri:

| | Dokümanları birbirine karşı kontrol eder | Kod yazıldıktan sonra yeniden ifade edilen bir gereksinimi fark eder | CI'da model olmadan çalışır |
|---|---|---|---|
| [Spec Kit](https://github.com/github/spec-kit) | evet: [`/speckit-analyze`](https://github.com/github/spec-kit/blob/main/templates/commands/analyze.md), bir ajan komutu | bir ajan komutu, [`/speckit-converge`](https://github.com/github/spec-kit/blob/main/templates/commands/converge.md), kodu spec'in şu anki haliyle karşılaştırır; "does **not** track changes" (değişiklikleri takip **etmez**) | belirtilmiyor |
| [Kiro](https://kiro.dev/docs/specs/best-practices/) | kontrol yok: tasarımı güncellemesini, sonra görevleri eşitlemesini siz istersiniz | otomatik değil | belirtilmiyor |
| Spec üzerinde CODEOWNERS kuralıyla `git diff` | hayır | değişikliği bir insan görür; hiçbir şey onun üzerine ne inşa edildiğini söylemez ve merge'den sonra açık kalan bir şey olmaz | evet |
| [Coherence](https://github.com/fireharp/coherence), [spec-drift](https://docs.rs/crate/spec-drift/0.2.0) | kodu dokümanlara karşı: bağlantılar, semboller, komutlar, örnekler | tek bir gereksinim için değil | evet |
| [OpenFastTrace](https://github.com/itsallcode/openfasttrace/blob/main/doc/user_guide.md) | evet, ID ile, kaynak koddaki etiketlere kadar | evet, yazar revizyon numarasını elle artırdığında | evet |
| [Doorstop](https://github.com/doorstop-dev/doorstop/blob/develop/docs/cli/validation.md) | evet, ID ile, her dosyada bir tane tutulan gereksinimler için | evet: aynı fikir, sertifikalı yazılım için yapılmış. [Requiem](https://danieleades.github.io/requiem/maintaining/fingerprints.html) aynı türden daha genç bir araç | evet |
| **Bu** | evet, ID ile | **evet, gereksinim ve kriter bazında; yeniden okunacak inşa edilmiş görevlerin ve etiketli testlerin adını verir** | **evet** |

Spec Kit ve Kiro çok daha yaygın kullanılıyor, Kiro ayrıca bir editöre yerleşik. İyi plan yapan bir ajan istiyorsanız ve inşa ettikten sonra spec'i hiç değiştirmiyorsanız onları kullanın. Bu kontrol Spec Kit'in `specs/` klasörlerini okumaz; dokümanların yukarıdaki üç dosyaya benzemesi gerekir. Bir denetim için gereksinim yazıyorsanız ya da her gereksinime ayrı bir dosya açmak sizi rahatsız etmiyorsa Doorstop kullanın. Bu araç ikisinin arasındaki durum için: bir ajanın inşa ederken kullandığı ve sürekli değişen birkaç sıradan markdown dosyası.

## Kanıtlar ve sınırlar

- **Kontrol, iki büyük örnek projeyi doğru okuyor.** Bu projelerde 521 satıra dayanarak yazılmış başka bir şey var. [`measure-drift.py`](scripts/measure-drift.py) her birini sırayla yeniden ifade ediyor ve 521'inin hepsi işaretleniyor. Yalnızca biçimlerini değiştirmek hiçbirini işaretletmiyor. CI bunu her push'ta tekrarlıyor. [`fuzz-trace-check.py`](scripts/fuzz-trace-check.py) aynısını, birçok farklı yazım tarzında üretilmiş küçük projelere yapıyor. İkisi de ayrıştırıcının bu tür dokümanları okuyabildiğini gösterir; gerçek projelerin ne sıklıkla saptığını değil.
- **Bir ajanı sapma bulmakta daha iyi yapmaz.** [18 çalıştırmada](evals/README.md#does-the-drift-check-help-an-agent), aramaları söylenen ajanlar değişen gereksinimleri kontrol varken de yokken de buldu. İki projeden birinde, kontrolle yapılan üç çalıştırmanın ikisi, kontrolün sessizliğine güvendikleri için daha kötü sonuç verdi: 8'de 8'e karşı 8'de 7.
- **İnceleme prompt'ları sade bir ajanı geçmiyor.** [Değerlendirme çalıştırmamız](evals/README.md#results) PRD incelemesinde ve ID'leri korumada fark bulmadı, dokümanlar arası çelişkileri bulmada ise küçük bir fark buldu: her biri üç çalıştırmada 0.71'e karşı 0.81. O çalıştırma 3.2.0 sürümünü kullandı; sapma kontrolünü kapsayan senaryo [henüz çalıştırılmadı](evals/#running-it).
- **[todo-cli](examples/todo-cli/)**, Claude Sonnet 5.5'in, sorularını yanıtlayan kimse olmadan, incelenmiş koda ve 91 teste kadar götürdüğü on satırlık bir fikir. 504 satırlık bir program için 56 kural fazla süreçtir; bu çalıştırma, proje boyutuna göre ölçeklemeden önce yapıldı.
- **[cronnext](examples/cronnext/)**, güncel prompt'larla yapılmış daha küçük bir çalıştırma: 275 satır kod ve 37 test. İçinde bir gereksinim, kod yazıldıktan sonra gerçekten değişti. Kontrolün ne söylediğini ve ardından ne olduğunu gösterir.
- **[url-shortener](examples/url-shortener/)**, bitmiş görünen bir spec, içindeki problemler ve komutların ondan çıkardığı plan: 12 RFC, kod yok.
- **Özel bir kütüphaneden [bir saha raporu](docs/field-report.md)**; bunu doğrulayamazsınız.

## Prompt'ları kurun

Kontrol onlar olmadan da çalışır. Onlar dokümanları sizin için yazar. Claude Code'da eklentiyi kurun:

```
/plugin marketplace add nurettincoban/ai-prd-workflow
/plugin install prd-workflow@ai-prd-workflow
```

> [!IMPORTANT]
> Claude Code'u şimdi yeniden başlatın. Çalışan bir oturum yeni skill'leri görmez; bu yüzden ilk komut `Unknown skill` hatası verir. Bu, kurulum bozukmuş gibi görünür ama oturum yalnızca eskimiştir.

Ardından mülakatı başlatın ve sonucu inceleyin:

```
/prd-workflow:create-prd
/prd-workflow:verify-prd
```

<details>
<summary><b>Codex, GitHub Copilot, Cursor, Gemini CLI, OpenCode, Devin veya herhangi bir sohbet asistanı</b></summary>

Skill'leri projenize kurun:

```bash
cd your-project
curl -fsSL https://raw.githubusercontent.com/nurettincoban/ai-prd-workflow/main/install.sh | bash -s -- .
```

Aynı nedenle kurulumdan sonra aracınızı yeniden başlatın. Codex'te `/create-prd` yerine `$create-prd` yazın. Bir sohbet asistanında (ChatGPT, Claude.ai, …) [komut tablosundan](#komutlar) bir prompt kopyalayıp yapıştırın.

</details>

Tam sıra, `install.sh`'nin komutlara verdiği kısa adlarla gösteriliyor. Eklentiyle her komut ön eki taşır: `/prd-workflow:extract-features`.

```
/create-prd          # mülakat → PRD.md   (kod zaten var mı? bunun yerine /document-existing)
/verify-prd          # boşluklar ve çelişkiler → iyileştirilmiş PRD.md + PRD-REVIEW.md
/extract-features    # → FEATURES.md
/generate-rules      # → RULES.md
/generate-rfcs       # → RFCs/ + RFCS.md, bağımlılık sırasıyla
/test-strategy       # → TEST-STRATEGY.md, daha hiçbir test yazılmadan
/implement-rfc 001   # plan → onayınız → kod → çalıştığının kanıtı
/review-rfc 001      # temiz bir bağlamda inceleme → reviews/REVIEW-RFC-001.md
```

Sıradaki adımdan emin olmadığınızda `/workflow-status`, gereksinimler değiştiğinde `/manage-changes` çalıştırın.

**Her projenin her adıma ihtiyacı yok.** Mülakat projenin boyutunu kaydeder ve sonraki komutlar buna göre ölçeklenir. Elinizdeki koda bir özellik eklemek için `/document-existing`'i bir kez, ardından `/manage-changes`, `/generate-rfcs` ve `/implement-rfc` çalıştırın. Zaten bir spec'iniz varsa `/verify-prd` ile başlayın.

## Komutlar

| Komut | Ne yapar | Yazdığı | Prompt |
|---|---|---|---|
| `/create-prd` | Fikriniz hakkında, her seferinde birkaç soruyla mülakat yapar | `PRD.md` | [görüntüle](interactive-prd-creation-prompt.md) |
| `/document-existing` | Mevcut bir kod tabanını okur, ardından kodun söyleyemediklerini sorar | `PRD.md`, `FEATURES.md`, `RULES.md` | [görüntüle](document-existing-prompt.md) |
| `/verify-prd` | Boşlukları, çelişkileri ve yazıldığı haliyle hayata geçirilemeyecek iddiaları bulur | `PRD.md`, `PRD-REVIEW.md` | [görüntüle](prd-comprehensive-verification-prompt.md) |
| `/extract-features` | Gereksinimleri kalıcı ID'li ve MoSCoW öncelikli özelliklere dönüştürür | `FEATURES.md` | [görüntüle](prd-to-features-prompt.md) |
| `/generate-rules` | Ajanın uyması gereken standartları belirler; bağımlılık sürümlerini paket kayıt sisteminden doğrular | `RULES.md` | [görüntüle](prd-to-rules-prompt.md) |
| `/generate-rfcs` | İşi bağımlılık sırasına göre küçük RFC'lere böler, ardından her birini taze bir okuyucuya eksikler için kontrol ettirir | `RFCs/`, `RFCS.md` | [görüntüle](prd-to-rfcs-prompt.md) |
| `/test-strategy` | Testler yazılmadan önce her RFC'nin testlerini planlar | `TEST-STRATEGY.md` | [görüntüle](testing-strategy-prompt.md) |
| `/implement-rfc <id>` | Plan yapar, onayınızı bekler, kodu yazar, sonra her kriteri kanıtlamak için derlemeyi ve testleri çalıştırır | kod, RFC durumu | [görüntüle](implementation-prompt-template.md) |
| `/review-rfc <id>` | Kodu temiz bir bağlamda RFC'ye, kurallara ve test planına göre inceler | `reviews/`, RFC durumu | [görüntüle](code-review-prompt.md) |
| `/manage-changes` | Bir değişikliği geçmiş kararlara ve kurallara göre kontrol eder, sonra etkilenen bütün dokümanları birlikte günceller | `changes/`, etkilenen dokümanlar | [görüntüle](prd-change-management-prompt.md) |
| `/workflow-status` | Nelerin bittiğini, nelerin saptığını ve sırada ne olduğunu raporlar | — | [görüntüle](workflow-status-prompt.md) |

`/implement-rfc` planı sunduktan sonra durup sizi bekler, `/review-rfc` ise aynı sohbette yazılmış kodu incelemez. Dosyalar çeliştiğinde `PRD.md`, `FEATURES.md`'nin; o `RULES.md`'nin; o da RFC'lerin önüne geçer. Komutlar hangi dosyayı esas aldığını söyler ve diğerini düzeltilmek üzere işaretler.

## Kurulum seçenekleri

`install.sh`, skill'leri her aracın aradığı yere koyar:

| Araç | Klasör | Komut çalıştırma |
|---|---|---|
| Claude Code | `.claude/skills/` ya da eklenti | `/create-prd` (eklenti: `/prd-workflow:create-prd`) |
| GitHub Copilot (VS Code, CLI) | `.agents/skills/` | `/create-prd` |
| Cursor | `.agents/skills/` | `/create-prd`, `/` menüsünden |
| Gemini CLI | `.agents/skills/` | `/create-prd` |
| OpenCode | `.agents/skills/` | `/create-prd` |
| Devin | `.agents/skills/` | `/create-prd` |
| Codex | `.agents/skills/` | `$create-prd` ya da `/skills` içinden seçin |

Bu deponun bir klonundan:

```bash
./install.sh /path/to/your/project            # iki klasör de (varsayılan)
./install.sh /path/to/your/project --claude   # yalnızca Claude Code
./install.sh /path/to/your/project --agents   # yalnızca diğer araçlar
```

- `install.sh`, düzenlediğiniz bir `SKILL.md` dosyasının üzerine asla yazmaz; `--force` önce yedek alır, sonra değiştirir. Pakete dahil `scripts/` ise her zaman sürümü takip eder, çünkü eski bir `trace-check.py` daha yeni bir lock dosyasını okuyamaz.
- `--ref <tag>` belirli bir [etiketli sürümü](https://github.com/nurettincoban/ai-prd-workflow/tags) kurar (kontrol için v3.3.0 veya sonrası gerekir); curl satırında `main` yerine aynı etiketi yazın: `…/ai-prd-workflow/<tag>/install.sh | bash -s -- . --ref <tag>`.
- v2'den mi yükseltiyorsunuz? Eski komut dosyalarını bir yedek klasörüne taşımak için `--remove-legacy` ekleyin.
- `bash` ve izlenebilirlik kontrolü için `python3` gerekir. Komutlar markdown dosyaları, `RFCs/`, `reviews/`, `changes/` ve `cold-reads/` klasörlerini ve proje kök dizinine `trace-lock.json` dosyasını yazar; bunları kodunuzla birlikte commit edin. Kaldırmak için `install.sh`'nin oluşturduğu skill klasörlerini silin.
- Kopyala-yapıştırı mı tercih ediyorsunuz? `./copy-prompt.sh --list` prompt'ları listeler, `./copy-prompt.sh <file>` birini panoya kopyalar.

## Katkıda bulunma

[CONTRIBUTING.md](CONTRIBUTING.md) dosyasına bakın. Kök dizindeki prompt dosyaları kaynaktır; geri kalan her şey onlardan üretilir ya da onlara göre kontrol edilir. Bu projeyi açık kaynak programına kabul ettiği için [Anthropic](https://www.anthropic.com)'e teşekkür ederiz.

MIT, [LICENSE](LICENSE) dosyasına bakın.
