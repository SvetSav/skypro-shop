# Repository Coverage

[Full report](https://htmlpreview.github.io/?https://github.com/SvetSav/skypro-shop/blob/python-coverage-comment-action-data/htmlcov/index.html)

| Name                             |    Stmts |     Miss |   Cover |   Missing |
|--------------------------------- | -------: | -------: | ------: | --------: |
| app/api/deps.py                  |       34 |        5 |     85% |45, 51, 55-56, 60 |
| app/api/v1/api.py                |        7 |        0 |    100% |           |
| app/api/v1/endpoints/auth.py     |       41 |        0 |    100% |           |
| app/api/v1/endpoints/cart.py     |       36 |        0 |    100% |           |
| app/api/v1/endpoints/health.py   |        5 |        1 |     80% |         9 |
| app/api/v1/endpoints/products.py |       26 |        0 |    100% |           |
| app/cli.py                       |       31 |       31 |      0% |     17-77 |
| app/core/config.py               |       10 |        0 |    100% |           |
| app/core/exceptions.py           |        7 |        0 |    100% |           |
| app/core/security.py             |       22 |        0 |    100% |           |
| app/db/base.py                   |        3 |        0 |    100% |           |
| app/db/session.py                |        8 |        2 |     75% |     34-35 |
| app/main.py                      |       10 |        1 |     90% |        26 |
| app/models/\_\_init\_\_.py       |        5 |        0 |    100% |           |
| app/models/cart.py               |       19 |        0 |    100% |           |
| app/models/product.py            |       14 |        1 |     93% |        35 |
| app/models/refresh\_token.py     |       12 |        0 |    100% |           |
| app/models/user.py               |       16 |        1 |     94% |        40 |
| app/schemas/\_\_init\_\_.py      |        5 |        0 |    100% |           |
| app/schemas/auth.py              |       10 |        0 |    100% |           |
| app/schemas/cart.py              |       11 |        0 |    100% |           |
| app/schemas/product.py           |       11 |        0 |    100% |           |
| app/schemas/user.py              |       21 |        0 |    100% |           |
| app/services/auth\_service.py    |       88 |       18 |     80% |59-66, 118, 122, 184-191 |
| app/services/cart\_service.py    |       59 |        1 |     98% |       146 |
| app/services/product\_service.py |       31 |        0 |    100% |           |
| app/tests/conftest.py            |       74 |        0 |    100% |           |
| app/tests/test\_auth.py          |      102 |        0 |    100% |           |
| app/tests/test\_cart.py          |      107 |        0 |    100% |           |
| app/tests/test\_cli.py           |       14 |        0 |    100% |           |
| app/tests/test\_products.py      |       70 |        0 |    100% |           |
| **TOTAL**                        |  **909** |   **61** | **93%** |           |


## Setup coverage badge

Below are examples of the badges you can use in your main branch `README` file.

### Direct image

[![Coverage badge](https://raw.githubusercontent.com/SvetSav/skypro-shop/python-coverage-comment-action-data/badge.svg)](https://htmlpreview.github.io/?https://github.com/SvetSav/skypro-shop/blob/python-coverage-comment-action-data/htmlcov/index.html)

This is the one to use if your repository is private or if you don't want to customize anything.

### [Shields.io](https://shields.io) Json Endpoint

[![Coverage badge](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/SvetSav/skypro-shop/python-coverage-comment-action-data/endpoint.json)](https://htmlpreview.github.io/?https://github.com/SvetSav/skypro-shop/blob/python-coverage-comment-action-data/htmlcov/index.html)

Using this one will allow you to [customize](https://shields.io/endpoint) the look of your badge.
It won't work with private repositories. It won't be refreshed more than once per five minutes.

### [Shields.io](https://shields.io) Dynamic Badge

[![Coverage badge](https://img.shields.io/badge/dynamic/json?color=brightgreen&label=coverage&query=%24.message&url=https%3A%2F%2Fraw.githubusercontent.com%2FSvetSav%2Fskypro-shop%2Fpython-coverage-comment-action-data%2Fendpoint.json)](https://htmlpreview.github.io/?https://github.com/SvetSav/skypro-shop/blob/python-coverage-comment-action-data/htmlcov/index.html)

This one will always be the same color. It won't work for private repos. I'm not even sure why we included it.

## What is that?

This branch is part of the
[python-coverage-comment-action](https://github.com/marketplace/actions/python-coverage-comment)
GitHub Action. All the files in this branch are automatically generated and may be
overwritten at any moment.