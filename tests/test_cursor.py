from uuid import uuid4
from datetime import datetime, timezone
from app.routers.products import encode_cursor, decode_cursor

def test_cursor_round_trip():
    created_at = datetime.now(timezone.utc).replace(microsecond=0)
    product_id = uuid4()
    encoded = encode_cursor(created_at, product_id)
    decoded_time, decoded_id = decode_cursor(encoded)
    assert decoded_time == created_at
    assert decoded_id == product_id
