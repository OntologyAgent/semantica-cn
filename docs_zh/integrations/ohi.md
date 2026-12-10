---
title: OHI 本体目录
description: 从 ohi.dev 加载已发布、不可变的本体 release，带大小与 SHA-256 校验。
source: integrations/ohi.md
source_version: 7233d668e7dd29552299f7a5950fe025d32affde
icon: "book-open"
---

> 按引用从 [OHI 目录](https://ohi.dev)加载 PROV-O、DCAT、SKOS 等已发布本体，对照目录校验下载文件，并用 `OntologyIngestor` 解析。

## 安装

```bash
pip install "semantica[ingest-ohi]"
```

OHI 免费开放，无需账号或 API key。

## 搜索目录

```python
from semantica.ingest import OhiIngestor

ingestor = OhiIngestor()

for hit in ingestor.search("provenance", limit=5):
    print(hit["reference"], hit["title"], hit["formats"])
```

每条结果都包含一个 `ingest_ontology()` 可接受的 `reference`，以及
release 元数据和可用的工件格式。

## 加载本体

```python
from semantica.ingest import OhiIngestor

ingestor = OhiIngestor()

ontology = ingestor.ingest_ontology("w3c/prov-o@2013")

print(len(ontology.data["classes"]), len(ontology.data["properties"]))
print(ontology.source_path)
print(ontology.metadata["ohi"]["artifact"]["sha256"])
```

`w3c/prov-o` 选取最新 release；`w3c/prov-o@2013` 固定到具体版本。版本
还可以进一步指名 revision，例如
`w3c/prov-o@2013-revision-2026-12-01`。

## 校验

一个 release 一经发布就永不改变。解析之前，ingestor 会：

- 通过目录解析引用并检查该 release；
- 选择一个 OWL 或 RDFS 工件（Turtle 优先，其次 RDF/XML）；
- 只从 `api.ohi.dev` 走 HTTPS 下载；
- 对照目录条目校验字节数与 SHA-256。

不匹配即抛 `ValidationError`，不会解析任何内容。工件以校验过的 URL
为基准解析，因此相对 RDF 标识符会对照目录（而非 ingestor 的临时文件）
来解析。

带版本的引用如 `w3c/prov-o@2013` 固定的是不可变字节：release 永不改
变，哈希校验确认的就是该工件。不带版本的 `w3c/prov-o` 解析到最新
release，因此后续发布可能改变它返回的字节；需要运行可复现时应使用
带版本的引用。

下载上限为 512 MiB（`max_artifact_bytes`），超限响应无法耗尽内存：目录
声明的大小在下载前就会被拒绝，流式响应也按同一硬上限读取。对已知超大
的 release 可传更大的值：

```python
ingestor = OhiIngestor(config={"max_artifact_bytes": 2 * 1024 * 1024 * 1024})
```

## 选择格式

默认 Turtle 优先于 RDF/XML。传 `format` 可指定工件：

```python
ontology = ingestor.ingest_ontology(
    "w3c/prov-o@2013",
    format="owl-rdfxml",
)
```

支持的取值为 `owl-turtle`、`rdfs-turtle` 与 `owl-rdfxml`。
LinkML、YAML 和 SHACL 工件不是本体，不会被自动选中。

## 元数据

解析出的 `OntologyData` 以工件 URL 作为 `source_path`
（`ontology.source_path`、`ontology.metadata["source_path"]` 与
`ontology.data["metadata"]["source_path"]` 三者一致）。若 RDF 未声明本体
标签，`ontology.data["name"]` 会回退到目录标题而不是临时文件名。
`metadata["ohi"]` 记录目录 release：

```python
{
    "reference": "w3c/prov-o@2013",
    "base_url": "https://api.ohi.dev/files/packages/w3c/prov-o/2013/",
    "namespace": "w3c",
    "name": "prov-o",
    "version": "2013",
    "title": "PROV Ontology",
    "published_at": "2013-04-30T00:00:00Z",
    "licenses": ["W3C"],
    "keywords": ["provenance"],
    "original_sources": ["https://www.w3.org/TR/prov-o/"],
    "dependencies": [],
    "artifact": {
        "format": "owl-turtle",
        "rdf_format": "turtle",
        "origin": "UPSTREAM",
        "url": "https://api.ohi.dev/files/packages/w3c/prov-o/2013/prov-o.ttl",
        "sha256": "7d203989f67b38bca572253942acc5a1bf24ce3ccfece16f072dcb4be2b79a96",
        "size_bytes": 68795,
    },
}
```

## 下游使用结果

`OntologyData` 是包装器而不是映射，也没有 `to_dict()`。接受本体字典的
API 需要传 `ontology.data`：

```python
from semantica.ontology import SHACLGenerator
from semantica.triplet_store import TripletStore

store = TripletStore()
store.store(knowledge_graph=knowledge_graph, ontology=ontology.data)

shacl = SHACLGenerator().generate(ontology.data)
```

`OntologyGenerator.generate_ontology()` 是另一回事：它从自己的
`entities`/`relationships` 输入构建新本体，并不直接消费这个对象。
