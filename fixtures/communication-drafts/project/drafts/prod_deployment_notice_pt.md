Assunto: Nova versão dos dados de vendas (3.4.0)

Prezados,

Informamos que a versão 3.4.0 dos dados de vendas foi publicada em produção hoje (25/11).

O que muda para você:
- Nova coluna `discount_amount` na tabela `gold.fct_sales_orders`, com o valor do desconto de cada encomenda.
- A tabela `gold.dim_store_legacy` está descontinuada e será removida na versão 3.6.0, prevista para janeiro de 2027. Por favor, usem a `gold.dim_store`.

Todos os testes de qualidade passaram em QA e o número de linhas é igual ao de produção (18 402 771).

Se você tiver qualquer dúvida, entre em contato com a nossa equipe pelo canal #sales-data-consumers.

Atenciosamente,
Equipe de dados comerciais
