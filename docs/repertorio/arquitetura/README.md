# Repertório de arquitetura (consulta opcional)

Este material complementa a decisão arquitetural em [planejar](../../../skills/planejar/SKILL.md); não substitui contrato ou ADR nem altera roteamento, autoridade, ambiente ou gates. Não se trata de lista de frameworks obrigatórios.

## Manifesto do repertório

- [Catálogo](catalogo.md): 16 decisões por contexto, alternativas, custos e contraprovas.
- [Pesquisa curada](pesquisa.md): fontes públicas, limites e estudos de caso sintéticos.
- [Exemplos executáveis](ensaios/arquitetura.py) e [testes](ensaios/test_arquitetura.py): somente Python 3.11+ stdlib.
- [Fixture de saída esperada](ensaios/resultado.json): valores sintéticos determinísticos, não log de uma máquina.

## Verificar exemplos

A partir desta pasta:

```sh
python -B -m unittest discover -s ensaios -v
python -B ensaios/arquitetura.py
```

Não instalar software para consultar. Os exemplos só criam dados descartáveis no diretório temporário selecionado pelo sistema; não usam rede, serviços, configurações ou dados pessoais. Comparar a saída com a fixture. A matriz de ambientes e os resultados de revisão ficam no PR, não nas regras permanentes. Para publicar ou provisionar um projeto concreto, usar a autoridade já prevista no contrato e as ferramentas do respectivo ambiente.
