# API quick examples

Register buyer:
```bash
curl -X POST http://127.0.0.1:8000/api/auth/register -H "Content-Type: application/json" -d '{"email":"buyer@example.com","password":"StrongPassword123","role":"buyer","full_name":"Example Buyer"}'
```

Register seller:
```bash
curl -X POST http://127.0.0.1:8000/api/auth/register -H "Content-Type: application/json" -d '{"email":"seller@example.com","password":"StrongPassword123","role":"seller","full_name":"Example Seller","business_name":"Highlands Supply Co","province":"Eastern Highlands","town":"Goroka"}'
```

Browse listings:
```bash
curl "http://127.0.0.1:8000/api/listings?q=coffee"
```

Create listing (replace TOKEN):
```bash
curl -X POST http://127.0.0.1:8000/api/listings -H "Authorization: Bearer TOKEN" -H "Content-Type: application/json" -d '{"title":"PNG Arabica Coffee","description":"Green coffee beans, wholesale enquiries welcome.","listing_type":"product","price":25,"currency":"PGK","quantity":500,"location":"Goroka, Eastern Highlands"}'
```

Create an RFQ:
```bash
curl -X POST http://127.0.0.1:8000/api/rfqs -H "Authorization: Bearer BUYER_TOKEN" -H "Content-Type: application/json" -d '{"listing_id":1,"title":"Coffee supply quotation","details":"Please quote 20 bags.","quantity":20}'
```

Send and accept a quote:
```bash
curl -X POST http://127.0.0.1:8000/api/quotes -H "Authorization: Bearer SELLER_TOKEN" -H "Content-Type: application/json" -d '{"rfq_id":1,"price":24,"quantity":20,"terms":"Collection in Port Moresby"}'
curl -X POST http://127.0.0.1:8000/api/quotes/1/accept -H "Authorization: Bearer BUYER_TOKEN"
```

Place an order and update fulfilment:
```bash
curl -X POST http://127.0.0.1:8000/api/orders -H "Authorization: Bearer BUYER_TOKEN" -H "Content-Type: application/json" -d '{"listing_id":1,"quantity":5}'
curl -X PATCH http://127.0.0.1:8000/api/orders/1 -H "Authorization: Bearer SELLER_TOKEN" -H "Content-Type: application/json" -d '{"status":"delivered","delivery_status":"dispatched","delivery_reference":"TRACK-001"}'
```
