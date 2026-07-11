def ethiopian_to_days(year: int, month: int, day: int) -> int:
    """
    Converts an Ethiopian date to an absolute number of days for easy difference calculation.
    In the Ethiopian calendar:
    - 12 months of 30 days
    - 13th month of 5 days (6 days in a leap year)
    - Leap year occurs when year % 4 == 3
    """
    leap_days = (year + 1) // 4
    total_days = (year * 365) + leap_days + ((month - 1) * 30) + day
    return total_days

def calculate_duration(in_y: int, in_m: int, in_d: int, out_y: int, out_m: int, out_d: int) -> int:
    """
    Returns the number of days between two Ethiopian dates.
    """
    checkin = ethiopian_to_days(in_y, in_m, in_d)
    checkout = ethiopian_to_days(out_y, out_m, out_d)
    return checkout - checkin

def calculate_price_for_stay(
    in_y: int, in_m: int, in_d: int,
    out_y: int, out_m: int, out_d: int,
    weekday_price: float, weekend_price: float
) -> tuple:
    """
    Calculates the total price considering weekday (Mon-Fri) and weekend (Sat-Sun) rates.
    Ethiopian Meskerem 1, 1992 = Monday (Sept 11, 2000 GC) is used as anchor.
    Returns (total_price, weekday_nights, weekend_nights).
    """
    ANCHOR_DAYS = ethiopian_to_days(1992, 1, 1)
    checkin_abs = ethiopian_to_days(in_y, in_m, in_d)
    checkout_abs = ethiopian_to_days(out_y, out_m, out_d)
    duration = checkout_abs - checkin_abs

    weekday_nights = 0
    weekend_nights = 0

    for i in range(duration):
        abs_day = checkin_abs + i
        dow = (0 + (abs_day - ANCHOR_DAYS)) % 7  # 0=Mon..4=Fri, 5=Sat, 6=Sun
        if dow >= 5:  # Saturday or Sunday
            weekend_nights += 1
        else:
            weekday_nights += 1

    total_price = (weekday_nights * weekday_price) + (weekend_nights * weekend_price)
    return total_price, weekday_nights, weekend_nights

def calculate_price_for_stay_by_duration(
    in_y: int, in_m: int, in_d: int,
    duration: int,
    weekday_price: float, weekend_price: float
) -> tuple:
    ANCHOR_DAYS = ethiopian_to_days(1992, 1, 1)
    checkin_abs = ethiopian_to_days(in_y, in_m, in_d)

    weekday_nights = 0
    weekend_nights = 0

    for i in range(duration):
        abs_day = checkin_abs + i
        dow = (0 + (abs_day - ANCHOR_DAYS)) % 7
        if dow >= 5:
            weekend_nights += 1
        else:
            weekday_nights += 1

    total_price = (weekday_nights * weekday_price) + (weekend_nights * weekend_price)
    return total_price, weekday_nights, weekend_nights

MONTHS_AMHARIC = ["መስከረም", "ጥቅምት", "ኅዳር", "ታኅሣሥ", "ጥር", "የካቲት", "መጋቢት", "ሚያዝያ", "ግንቦት", "ሰኔ", "ሐምሌ", "ነሐሴ", "ጳጉሜን"]
