> ## Documentation Index
> Fetch the complete documentation index at: https://docs.coingecko.com/llms.txt
> Use this file to discover all available pages before exploring further.

# Derivatives Tickers List

> To query all the tickers from derivatives exchanges on Coingecko

#### Notes

* Results match any of `coin_ids` and `rwa_ids`, then are narrowed by `exchange_ids` and `contract_type`.
* Maximum of **250** IDs per request. Wildcard searches are not supported.
* Unknown IDs are ignored. Returns `[]` if nothing matches.
* Only tickers traded in the last 24 hours are included, based on `last_traded_at`. To get all tickers of an exchange, including ones not recently traded, use [Derivatives Exchange Data by ID](https://docs.coingecko.com/reference/derivatives-exchanges-id.md) with `include_tickers=all`.
* `open_interest` and `volume_24h` values are in USD.

**Cache / Update Frequency:**

#### SDK Examples

New to the SDK? Install and authenticate the `client` first:\

[TypeScript](https://docs.coingecko.com/docs/sdk-typescript.md) | [Python](https://docs.coingecko.com/docs/sdk-python.md)

```typescript TypeScript theme={null}
const response = await client.derivatives.get();

console.log(JSON.stringify(response, null, 2));
```

```python Python theme={null}
response = client.derivatives.get()

print(response)
```


## OpenAPI

````yaml openapi-specs/pro-api.json get /derivatives
openapi: 3.0.0
info:
  title: CoinGecko Pro API
  version: 3.0.0
servers:
  - url: https://pro-api.coingecko.com/api/v3
security:
  - headerAuth: []
  - queryAuth: []
paths:
  /derivatives:
    get:
      summary: Derivatives Tickers List
      description: To query all the tickers from derivatives exchanges on CoinGecko
      operationId: derivatives-tickers
      parameters:
        - name: coin_ids
          in: query
          required: false
          description: |-
            Coins' IDs, comma-separated if querying more than 1 coin. 
            *refers to [`/coins/list`](/reference/coins-list)
          schema:
            type: string
            default: bitcoin
        - name: rwa_ids
          in: query
          required: false
          description: |-
            RWAs' IDs, comma-separated if querying more than 1 RWA. 
            *refers to [`/rwas/list`](/reference/rwas-list)
          schema:
            type: string
            default: gold
        - name: exchange_ids
          in: query
          required: false
          description: >-
            Derivatives exchanges' IDs, comma-separated if querying more than 1
            exchange. 

            *refers to
            [`/derivatives/exchanges/list`](/reference/derivatives-exchanges-list)
          schema:
            type: string
            default: binance_futures
        - name: contract_type
          in: query
          required: false
          description: Filter by contract type.
          schema:
            type: string
            enum:
              - perpetual
              - futures
        - name: page
          in: query
          required: false
          description: |-
            Page through results. 
            Default: 1
          schema:
            type: integer
        - name: per_page
          in: query
          required: false
          description: |-
            Total results per page. 
            Default: 100 
            Valid values: 1...250
          schema:
            type: integer
        - name: order
          in: query
          required: false
          description: Sort result by field.
          schema:
            type: string
            enum:
              - open_interest_desc
              - open_interest_asc
              - volume_desc
              - volume_asc
      responses:
        '200':
          description: List of derivative tickers
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/DerivativesTickers'
              example:
                - market: Binance (Futures)
                  symbol: BTCUSDT
                  index_id: BTC
                  coin_id: bitcoin
                  rwa_id: null
                  exchange_id: binance_futures
                  price: '77034.8'
                  price_percentage_change_24h: -1.1733397846861013
                  contract_type: perpetual
                  index: 76691.4276087
                  basis: -0.138769748300737
                  spread: 0.01
                  funding_rate: 0.004308
                  open_interest: 7497508223.83
                  volume_24h: 9623150393.3656
                  last_traded_at: 1779807819
                  expired_at: null
                - market: Binance (Futures)
                  symbol: XAUUSDT
                  index_id: XAU
                  coin_id: null
                  rwa_id: gold
                  exchange_id: binance_futures
                  price: '3591.86'
                  price_percentage_change_24h: -3.870959116553918
                  contract_type: perpetual
                  index: 3593.49822909
                  basis: -0.045388370100660796
                  spread: 0.01
                  funding_rate: 0.003886
                  open_interest: 506807819.05
                  volume_24h: 4793832682.103766
                  last_traded_at: 1795163454
                  expired_at: null
components:
  schemas:
    DerivativesTickers:
      type: array
      items:
        type: object
        required:
          - market
          - symbol
          - index_id
          - coin_id
          - rwa_id
          - exchange_id
          - price
          - price_percentage_change_24h
          - contract_type
          - index
          - basis
          - spread
          - funding_rate
          - open_interest
          - volume_24h
          - last_traded_at
          - expired_at
        properties:
          market:
            type: string
            description: Derivative market name
          symbol:
            type: string
            description: Derivative ticker symbol
          index_id:
            type: string
            description: Identifier of the derivative's underlying index
          coin_id:
            type: string
            nullable: true
            description: Derivative underlying asset coin ID
          rwa_id:
            type: string
            nullable: true
            description: Derivative underlying asset RWA ID
          exchange_id:
            type: string
            description: Derivative exchange ID
          price:
            type: string
            description: Derivative ticker price
          price_percentage_change_24h:
            type: number
            description: Derivative ticker price percentage change in 24 hours
          contract_type:
            type: string
            description: Derivative contract type
          index:
            type: number
            description: Derivative underlying asset price
          basis:
            type: number
            description: Difference of derivative price and index price
          spread:
            type: number
            description: Derivative bid-ask spread
          funding_rate:
            type: number
            description: Derivative funding rate
          open_interest:
            type: number
            description: Derivative open interest
          volume_24h:
            type: number
            description: Derivative trading volume in 24 hours
          last_traded_at:
            type: number
            description: Derivative last traded time in UNIX timestamp
          expired_at:
            type: number
            nullable: true
            description: Derivative expiry time in UNIX timestamp
  securitySchemes:
    headerAuth:
      type: apiKey
      in: header
      name: x-cg-pro-api-key
      description: >-
        Learn how to [set up your API
        key](https://docs.coingecko.com/docs/setting-up-your-api-key)
    queryAuth:
      type: apiKey
      in: query
      name: x_cg_pro_api_key
      description: >-
        Learn how to [set up your API
        key](https://docs.coingecko.com/docs/setting-up-your-api-key)

````

This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.