from datetime import date, datetime


def test_load_config(config):
    assert config["period_start"] == date(2027, 2, 1)
    assert config["period_end"] == date(2027, 2, 21)
    assert config["report_cutoff"] == datetime(2027, 2, 22, 8, 0)
    assert config["daily_rate"] == {"Economy": 11000, "Comfort": 14000}
    assert "sunday" not in config["payable_weekdays"]
    assert config["deposit"]["amount"] == 100000
