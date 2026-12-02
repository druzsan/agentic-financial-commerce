# Price series

One file per product: month-end prices over ten years, starting at 100.

The series are **not** the data of any real product. They are derived from public chart data of
real index products, so that they behave like real markets, and then changed:

- random noise on every monthly return,
- for managed funds an additional cost drag and a larger deviation from their basis,
- rescaling to a start value of 100.

The two real estate funds have no listed basis; their series are generated.

`tools/prepare_prices.py` documents exactly how the files were made. The files are loaded into
the database of each provider by `python -m gateway.initialise`.
