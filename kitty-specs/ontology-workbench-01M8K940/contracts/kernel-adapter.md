# Contract: 内核适配层

**Mission**: ontology-workbench-01M8K940 | **Version**: 草案 4（草案 3 + 任务拆分后点明点名函数与测试的位置） | 依据：[research.md](../research.md) R1–R3、R11

## 定位

`semantica/workbench/kernel/` 是工作台里**唯一**允许导入 Semantica 内部模块（`semantica.ontology`、`semantica.ingest`、`semantica.change_management`、`semantica.llms` 等）的目录，没有例外。路由、服务与编排器只认本契约定义的数据类。契约以**行为**而非内核实现为依据：上游合并后只要本契约的测试仍通过，工作台不受影响。

内核存在进程级单例，因此适配层用一把锁把所有内核调用串行化（G-16）。

## 公开函数

```python
def resolve_source(source: SourceSpec, roots: dict[str, Path]) -> ResolvedSource: ...
    # 每次打开时：解析真实路径并校验在允许根之下、是常规文件、不超过大小上限；计算内容指纹；返回脱敏预览。
    # 位置：semantica/workbench/services/source.py（它不调用内核，不属于适配层；适配层只接收已解析的来源）。

def normalize_entities_relationships(
    data: Mapping[str, Any], terms: TermMap, options: NormalizeOptions
) -> NormalizedInput: ...
    # 对象转字典；类型/关系/字段名经术语映射得到 ASCII 标识；剔除 None 与空字符串并分别计数；
    # 检测同名冲突并按规则消歧；关系两端类型归一到规范类名。

def generate_from_data(normalized: NormalizedInput, options: GenerateOptions) -> KernelResult: ...
    # 引擎固定以 version="1.0"、use_speaking_iris=True 构造、关闭大模型客户端、validate=False。

def import_ontology_file(resolved: ResolvedSource) -> ImportResult: ...
    # 导入模式：保留原 IRI；适配层自行从解析图提取 owl:imports 与 rdfs:comment；按判定树产出对账。

def apply_draft_ops(current: CanonicalOntology, ops: Sequence[DraftOp], terms: TermMap) -> CanonicalOntology: ...
    # 草稿可逆编辑的唯一入口；产出必须再经 canonicalize 与 run_quality 才能落盘。

def canonicalize(raw: Mapping[str, Any], meta: CanonicalMeta) -> CanonicalOntology: ...
    # 规范形态；生成/编辑模式覆盖 uri 为自铸 IRI，导入模式保留原 IRI；排序；剔除易变字段。

def content_hash(ontology: CanonicalOntology) -> str: ...
    # 规范 JSON（键排序、无空白、UTF-8）的 SHA-256。

def run_quality(ontology: CanonicalOntology, source: NormalizedInput | None, thresholds: Thresholds) -> QualityOutcome: ...

def diff(base: CanonicalOntology | None, target: CanonicalOntology) -> DiffResult: ...
    # base 为 None 表示首次发布（空本体）；规范形态上的确定性差异；与内核 diff_ontologies 交叉校验。

def build_export_view(ontology: CanonicalOntology, version_label: str) -> ExportView: ...
    # 见 §导出视图。

def export_owl(view: ExportView, fmt: OwlFormat) -> str: ...
    # 支持 turtle / xml / pretty-xml / json-ld / n3；其余格式在入口处拒绝。

def verify_export(text: str, expected: CanonicalOntology) -> RoundTripReport: ...
    # 两道核对，针对最终文本：(1) 标识符级——解析后按 rdf:type 分组，断言每个 IRI 及其定义域、值域、父类集合
    # 与按规范形态独立构造的期望逐项相等（空 ⇔ 空）；(2) 内容级——以 expected 的基址、名称、版本为来源
    # 重新导入 → 规范化 → content_hash 等于 expected 的哈希。任一不满足即抛 KernelFailure。

def export_shacl(view: ExportView, options: ShaclOptions) -> ShaclOutput: ...
    # include_inherited 固定为 False；返回文本、期望集合与实际集合，逐项相等才通过。

def build_data_graph(...) -> "rdflib.Graph": ...
def validate_shacl(data_graph, shapes_text) -> ShaclResult: ...
    # 引擎缺失时抛 CapabilityUnavailable，由服务层转成 503。

def suggest_growth(ontology: CanonicalOntology, normalized: NormalizedInput) -> GrowthSuggestions: ...

# llm.py
def make_llm(provider: str, model: str, *, api_key: str | None = None, base_url: str | None = None) -> LlmClient: ...
    # 返回可注入假实现的接口；generate_structured 自带校验与有限次修复循环。
```

## 规范形态（CanonicalOntology）

```json
{
  "name": "SupplierOntology",
  "version": "1.0",
  "base_uri": "https://example.org/supplier/",
  "origin": "generated",
  "imports": [],
  "classes": [
    { "name": "Contract", "identifier": "Contract", "label": "合同", "comment": "", "parent": null, "properties": [] },
    { "name": "Supplier", "identifier": "Supplier", "label": "供应商",
      "comment": "", "parent": null, "properties": ["name", "revenue"] }
  ],
  "properties": [
    { "name": "name", "type": "data", "label": "名称", "comment": "",
      "domain": ["Supplier"], "range": "xsd:string", "source_names": ["名称"] },
    { "name": "supplies", "type": "object", "label": "供货", "comment": "",
      "domain": ["Supplier"], "range": ["Contract"], "source_names": ["供货"] }
  ]
}
```

规范化规则：

1. `classes` 按 `name` 排序，`properties` 按 `name` 排序；类内 `properties` 排序并去重；`domain`、对象属性的 `range`、`source_names` 排序并去重。
2. 标识符：`origin` 为 `generated` 或 `edited` 时，`uri` 由适配层以 `base_uri` + 本地名铸造并覆盖内核结果；`base_uri` 必须以 `http://` 或 `https://` 开头、以 `/` 结尾、不含 `#`，否则拒绝项目创建（非 `http(s)` 基址会被导出器铸成 `file:///` 路径）；`origin` 为 `imported` 时**保留原 IRI**。
3. 剔除：`metadata.generated_at`、`validation`、内核的诊断计数。`entity_count` 随来源规模变化而与本体结构无关，默认不参与哈希，另存于快照的旁路信息。**`source_names` 是溯源信息，同样不参与内容哈希**（由快照的 `term_map_hash` 覆盖）；往返核对比较的是参与哈希的投影。
4. 数据属性的 `range` 统一为**非空的 `xsd:` 前缀**标量字符串（导出器只放行 `xsd:` 与绝对地址，其余会被重铸成本地类）；对象属性的 `range` 只保留规范类名，每个都必须指向存在的类。
5. `parent` 形成环或指向自身时置为 `null` 并产生告警。
6. `label` 为空时规范化为 `name`（导出器对空标签回退为名字；先规范化才能保证往返一致）。
7. 类条目的 `properties` 列表是派生字段：规范化后恒等于「定义域包含该类的属性集合」，因此可以由 `domain` 重建。

## 导出视图（Export View）

内核的 OWL 导出器不按类条目的 `uri` 解析引用：它以顶层 `ontology["uri"]` 为锚新建命名空间管理器，把**名字**按 Pascal 规则重铸（`Term_1a2b3c4d` 会变成 `Term1a2b3c4d`），且只读类条目的 `subClassOf`、不读 `parent`。只「钉死版本 1.0」不足以消除悬空与丢失。因此适配层在调用导出器之前构造一份导出视图：

| 导出视图的键 | 取值 | 依据 |
|--------------|------|------|
| 顶层 `uri` | 规范形态的 `base_uri` | 导出器以它为锚（`ont/owl_generator.py:177-186`） |
| 顶层 `name` | 规范形态的 `name` | 只经本体头的 `rdfs:label` 往返（`ont/owl_generator.py:244-245`），不设即丢 |
| 顶层 `version` | `"1.0"` | 非 `"1.0"` 时 base 被追加 `v{版本}/`（`ont/namespace_manager.py:98-100`） |
| 引擎的 `use_speaking_iris` | `True` | 关闭时改用哈希 IRI |
| 每个类与属性的 `uri` | 规范形态里的绝对 IRI | 类声明优先取条目 `uri`（`ont/owl_generator.py:366`） |
| `domain`、对象属性的 `range` | 对应类的**绝对 IRI** | 导出器对 `http(s)` 开头的值直通（`ont/owl_generator.py:192-194`），其余按名字重铸 |
| 每个类的 `subClassOf` | 由 `parent` 映射为父类的绝对 IRI | 导出器只读 `subClassOf`/`subclassOf`（`ont/owl_generator.py:266`） |

数据属性的 `range` 保持 `xsd:` 前缀形式（导出器按命名空间表解析）。项目的 `version_label` 只在导出后由适配层写入版本信息三元组，不进入内核参数。

导出器**从不写出**属性条目的 `rdfs:comment`（`ont/owl_generator.py:271-322`），也不写 `owl:imports`。因此适配层在导出之后补写这两类三元组（连同版本信息），再序列化为**最终文本**；两道核对针对的是最终文本。

无论导出视图多么小心，**最终保证来自两道核对**（G-12）。其一是**标识符级**：解析最终文本，按 `rdf:type` 分组（类、对象属性、数据属性各自比对，避免把数据属性改成对象属性后集合不变），把每个 IRI 及其定义域、值域、父类集合与按规范形态独立构造的期望逐项比对（空 ⇔ 空）。其二是**内容级**：以**期望形态**的 `base_uri`、`name`、`version` 为来源（不从文件里读）重新导入并规范化，内容哈希等于原规范形态。只做内容级核对是不够的——规范形态的哈希基于本地名，一个悬空的 IRI（路径错了、本地名没错）重新导入后会得到相同的哈希；反过来只做标识符级核对则发现不了被丢掉的标签与注释。两个变异用例证明两道缺一不可：基址路径改错而本地名不变 → 标识符级红、内容级不变；删去 `rdfs:label` → 标识符级不变、内容级红。

SHACL 生成读取的是类条目的 `parent`（`ont/ontology_generator.py:1186`）且按类名精确匹配形状，因此 SHACL 走另一条路径：传入规范类名、`include_inherited` 固定为 `False`、多值域由适配层拆成多个属性条目或生成 `sh:or`，再按逐项集合相等核对（G-7）。

## 引擎版本参数

适配层固定以 `version="1.0"` 构造引擎。聚焦复核的探针表明：导出视图完整时这一条**并非必要**（引擎版本设为 2.3.0、视图完整，结果相同）。保留它只是为了少一个变量，不作为任何保证的依据；充分的保证来自导出视图与两道核对。

## 导入对账的判定树

对源文件解析出的每个三元组（空白节点标识规范化之后），**按下面的顺序判定、命中即止**，因此恰好落入一类。文件必须恰有一个本体声明（`rdf:type owl:Ontology`），否则导入失败。

1. 主语或客体是空白节点 → `restriction`（限制与匿名类表达式）。
2. 谓词是注解属性（文件内声明为 `owl:AnnotationProperty` 的，或固定清单：`rdfs:label`、`rdfs:comment`、`skos:*`、`dcterms:*`、`owl:versionInfo`）：`rdfs:label`/`rdfs:comment` 且主语是文件内声明的类或属性，或 `rdfs:label` 且主语是本体本身 → **已建模**；其余 → `annotation_other`。
3. 谓词是 `rdf:type` 且客体是 `owl:Class`、`owl:ObjectProperty` 或 `owl:DatatypeProperty`（本地声明）→ **已建模**。
4. 谓词是 `rdfs:subClassOf`、`rdfs:domain`、`rdfs:range` 且主语是文件内声明的类或属性：客体是文件内声明的类，或非空的 `xsd:` 数据类型 → **已建模**；客体是别的 IRI（文件外的类或数据类型）→ `external_reference`。
5. 谓词是 `owl:imports` 且主语是本体本身 → **已建模**。
6. 主语是文件内声明的类、属性或本体本身（其余公理与声明，如 `rdfs:subPropertyOf`、`owl:inverseOf`、`rdf:type owl:FunctionalProperty`）→ `axiom_other`。
7. 主语既不是文件内声明的类、属性，也不是本体本身 → `individual`。
8. 以上都不是 → **导入失败**（封闭清单没有「其他」）。

「已建模」的计数**不是按这棵树数出来的**，而是由规范形态反推得到的三元组集合的大小（类声明、属性声明、定义域、值域、父类、标签、注释、导入声明）；测试断言两者一致。指向文件外类或数据类型的子类关系与值域不进入规范形态（规范形态只引用本地声明），它们被如实计入 `external_reference` 并产生质量告警；是否把它们纳入建模是开放问题（见 research.md 的 Q-13）。


`source_names` 是工作台的溯源信息，不出现在任何文件里；因此它**不参与内容哈希**（由快照的 `term_map_hash` 覆盖），往返核对比较的是参与哈希的投影。

## 保证（每条都指向具体的夹具与测试）

| # | 保证 | 对应的已知内核行为 | 夹具 / 测试 |
|---|------|--------------------|-------------|
| G-1 | `generate_from_data` 的输出中不存在两个类或属性共用一个 IRI | 中文名的 IRI 静默撞车（R1 C4） | `test_normalize_in.py::test_no_iri_collision` |
| G-2 | 输出中没有任何名为兜底名的属性；每个来源关系类型与字段各对应一个独立属性 | 中文属性名折叠（R1 C4） | `test_normalize_in.py::test_no_fallback_names` |
| G-3 | 来源中每个类名与标签的原文都保留在 `label` 或 `source_names` 中 | 同上 | `test_normalize_in.py::test_labels_preserved` |
| G-4 | 数值字段的数据类型不会因 `None` **或空字符串** 变成字符串；两类被剔除的值分别计数并写入报告 | R1 C6；R11 | `test_normalize_in.py::test_empty_values` |
| G-5 | 关系名与字段名同名、类型名归一后重名时不抛错，按规则消歧并记录 | R1 C7 | `test_normalize_in.py::test_name_collisions` |
| G-6 | 同一输入、同一术语映射、同一配置 → 同一 `content_hash`；规范形态的所有列表必然已排序去重 | R1 C8；R11 | `test_canonical.py`（直接断言排序；≥16 个种子；去掉排序的变异变红） |
| G-7 | `export_shacl` 解析后的（目标类、路径、类或数据类型）集合与期望集合**逐项相等**；多值域不静默取第一个 | 对象属性静默丢失（R3）；多值域截断（R11） | `test_export_roundtrip.py::test_shacl_set_equality`（多值域夹具） |
| G-8 | 对象属性的 `domain`/`range` 全部指向规范类名，不含原始类型名 | R1 C9 | `test_normalize_in.py::test_endpoints_normalized` |
| G-9 | `run_quality` 对类数为 0 的本体必判不通过 | 空本体通过质量门（R3） | `test_quality.py::test_empty_ontology_fails` |
| G-10 | 数据驱动路径不构造大模型客户端、不产生告警 | 默认构造即建客户端（R2） | `tests/workbench/services/test_generation_service.py::test_no_llm_client` |
| G-11 | 不把内核的 `validation.valid` 或 `validator_valid` 作为质量依据 | R1 C1 | `test_quality.py::test_builtin_flag_ignored`（把内置标志改成假，报告不变） |
| G-12 | `export_owl` 的**最终文本**通过两道核对：(a) 标识符级——解析后按 `rdf:type` 分组，每个 IRI 及其定义域、值域、父类集合与按规范形态独立构造的期望逐项相等（空 ⇔ 空）；(b) 内容级——以期望形态的基址、名称、版本为来源重新导入并规范化，内容哈希等于原规范形态。变异验证：基址路径改错而本地名不变 → (a) 红、(b) 不变；删去 `rdfs:label` → (a) 不变、(b) 红 | 导出按名字重铸定义域/值域、只读 `subClassOf`（R11） | `test_export_roundtrip.py`（夹具：类层级、`Term_xxxxxxxx`、多值域、非 `"1.0"` 项目版本、`#` 结尾的 base 被拒） |
| G-13 | 导入对账：每个三元组按有序、命中即止的判定树恰好归入一类；`modeled` 由规范形态反推，`modeled + Σ unmodeled == total`；落不进判定树即失败；原 IRI、导入声明与注释保留 | 内核不提取导入声明、注释存取字段不一致（R11）；FIBO 切片直接往返大量丢失（两次探针分别测得 167→53 与总数 178，口径不同） | `test_import_census.py`（夹具：含导入声明、注释、个体、限制、外部类引用；不钉具体数字） |
| G-14 | `apply_draft_ops` 的产出必经 `canonicalize` 与 `run_quality`；非法编辑（自指父类、指向不存在的类的值域、与既有标识符重名）被拒绝 | 唯一不经内核的写路径 | `test_draft_ops.py` |
| G-15 | 每次运行记录全部来源的内容指纹；快照绑定这些指纹 | 可复现性（NFR-009） | `tests/workbench/services/test_source_service.py::test_source_fingerprint` |
| G-16 | 内核调用被单锁串行化 | 内核存在进程级单例（R11） | `test_gate.py`（能探测重叠的假内核） |

## 失败形态

适配层只抛三类异常，服务层负责转成 HTTP 状态：

| 异常 | 含义 | HTTP |
|------|------|------|
| `InputRejected` | 来源无法使用（路径越界、非常规文件、格式不符、空输入、不可消歧的冲突、非法编辑、base 不合规） | 400 |
| `KernelFailure` | 内核调用失败或输出未通过任一保证（含 G-7、G-12、G-13） | 500，并带内核版本与复现参数 |
| `CapabilityUnavailable` | 所需可选能力缺失（SHACL 引擎、三元组库、大模型） | 503 |

## 测试夹具（全部虚构）

| 夹具 | 覆盖 |
|------|------|
| 中文类型与字段（含 `公司`/`人物` 这类会撞 IRI 的组合） | G-1、G-2、G-3 |
| 数值字段分别含 `None` 与 `""` | G-4 |
| 关系名与字段名同名；`Person` 与 `Persons` 并存 | G-5 |
| 抽取器产出的对象输入（需先转字典） | G-8 |
| 小样本（每种类型 1 条） | 频次门槛可设为 1 |
| 含三级类层级与一个待命名术语（`Term_xxxxxxxx`） | G-12 |
| 对象属性带多值域（如 {Organization, Company}） | G-7 |
| 项目版本号为非 `"1.0"`（如 `2.3.0`） | G-12 |
| 含 `owl:imports`、`rdfs:comment`、个体与限制的本体文件（仓库内 FIBO 切片若无某类元素则自造） | G-13 |
| 仓库内 `cookbook/introduction/corporate_ontology.ttl` | 导入与往返 |
| 仓库内 `examples/fibo-lei/` | 导入对账、形状生成、校验的通过与不通过 |
