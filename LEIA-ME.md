# OndeCompro em Maringá?

App pessoal (sem fins comerciais) que compara os preços dos mercados de Maringá.
Link: https://jpjao26-debug.github.io/ondecompro-maringa/

## Como funciona (tudo na nuvem, sem usar o PC)

- O robô roda sozinho no GitHub, todos os dias, e publica o app.
- **Mercados com loja online:** Muffato (João Paulino), Atacadão (Fernão Dias), Amigão e Condor (Av. Paraná).
- **Só encarte (lido por IA):** Lejon, Max Atacadista e Assaí. O Assaí bloqueia os servidores do GitHub,
  então na nuvem ele costuma vir vazio.
- **Para ver se deu certo:** https://github.com/jpjao26-debug/ondecompro-maringa/actions

## O que tem nesta pasta

| Arquivo / pasta | Para que serve |
|---|---|
| `enviar_mudancas.bat` | Manda para o GitHub as mudanças que o Claude deixou na pasta. |
| `coletor/` | O robô (Python). |
| `site/` | O app. |
| `dados/` | Histórico de preços e encartes já lidos. |
| `nuvem/robo.yml` | Os horários e passos do robô no GitHub. |

## Se algo der errado

- Em **Actions**, abra a última execução e veja o passo que ficou vermelho.
- Para rodar na hora: **Actions → Robô de preços → Run workflow**.
