# qiwi-wallet-personal-tests

Тестовое задание по API QIWI Wallet Personal.

- `contract` - локальные проверки без запроса в QIWI;
- `live` - запросы в API, нужны токен и номер кошелька.

Платежный тест отдельно помечен как `payment`, потому что он должен создавать перевод на 1 рубль.

## Что проверяется

- тело запроса P2P-платежа на 1 рубль;
- запрет нулевой и отрицательной суммы;
- доступность API через историю платежей;
- запрос истории без авторизации;
- баланс рублевого кошелька больше 0;
- создание P2P-платежа на 1 рубль;
- проверка статуса транзакции после создания платежа.

В документации я не нашел отдельного метода "исполнить платеж" для P2P-перевода. Для этого сценария использую ответ `POST /sinap/api/v2/terms/99/payments`: если вернулся `transaction.state.code = Accepted`, считаю, что платеж принят в обработку. Потом дополнительно запрашиваю транзакцию по id.

Для баланса добавлен повторный запрос с `timeout=1000&alias=qw_wallet_rub`, если рублевый счет есть, но объект `balance` пустой.

## Структура

```text
src/qiwi_client.py
tests/test_qiwi_wallet_personal.py
postman/qiwi-wallet-personal.postman_collection.json
postman/qiwi-wallet-personal.postman_environment.json
```

## Установка

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

В `.env` нужно заполнить:

```text
QIWI_TOKEN=
QIWI_WALLET=
QIWI_RECIPIENT_WALLET= (нужен только для платежного теста)
```

## Запуск

Без реального API:

```bash
pytest -m contract -v
```

Live-тесты без платежа:

```bash
pytest -m "live and not payment" -v
```

Тест с переводом 1 рубля:

```bash
QIWI_ALLOW_REAL_PAYMENT=true pytest -m payment -v
```

## Postman

Перед запуском нужно заполнить в окружении:

- `token`;
- `wallet`;
- `recipientWallet`.

В запросе создания платежа `paymentId` генерируется в pre-request script. `transactionId` сохраняется из ответа и используется в следующем запросе.

