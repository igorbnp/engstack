# Exemplos executáveis das provas

Cada arquivo mostra uma técnica: um caso certo, um defeito plantado e o oráculo que separa os dois. Eles testam **funções escritas dentro do próprio exemplo**, não o Engstack. Por isso ficam fora de `testes/`: verde aqui não diz nada sobre a casa.

```sh
python -B -m unittest discover -s docs/provas/exemplos -v
```

Copie a técnica para o seu projeto e troque a função do exemplo pela sua.
