"""Milk pricing: rate per litre from fat % and SNF %."""
import config


def is_low_quality(milk_type, fat, snf):
    rules = config.MILK_RULES[milk_type]
    return fat < rules["min_fat"] or snf < rules["min_snf"]


def calculate_rate(milk_type, fat, snf):
    """
    Return (rate_per_litre, quality) where quality is "OK" or "LOW".

    rate = fat x fat_rate + snf x snf_rate
    LOW quality milk gets LOW_QUALITY_PENALTY deducted from the rate.
    """
    rules = config.MILK_RULES[milk_type]
    rate = fat * rules["fat_rate"] + snf * rules["snf_rate"]
    quality = "OK"
    if is_low_quality(milk_type, fat, snf):
        rate = rate * (1 - config.LOW_QUALITY_PENALTY)
        quality = "LOW"
    return round(rate, 2), quality


def calculate_amount(litres, rate):
    return round(litres * rate, 2)
