def amount_to_words(amount):
    """
    Convert amount (number) to words (Indian numbering system)
    Handles both float and integer inputs
    """
    # Convert to integer (rupees only - remove paise)
    amount = int(round(float(amount)))

    ones = ['', 'One', 'Two', 'Three', 'Four', 'Five', 'Six', 'Seven', 'Eight', 'Nine']
    tens = ['', 'Ten', 'Twenty', 'Thirty', 'Forty', 'Fifty', 'Sixty', 'Seventy', 'Eighty', 'Ninety']
    teens = ['Ten', 'Eleven', 'Twelve', 'Thirteen', 'Fourteen', 'Fifteen', 'Sixteen',
             'Seventeen', 'Eighteen', 'Nineteen']

    def convert_less_than_hundred(num):
        if num < 10:
            return ones[num]
        elif 10 <= num < 20:
            return teens[num - 10]
        else:
            return tens[num // 10] + (' ' + ones[num % 10] if num % 10 != 0 else '')

    def convert_less_than_thousand(num):
        if num < 100:
            return convert_less_than_hundred(num)
        else:
            return ones[num // 100] + ' Hundred' + (
                ' ' + convert_less_than_hundred(num % 100) if num % 100 != 0 else '')

    if amount == 0:
        return "Zero Rupees"

    parts = []
    crore = amount // 10000000
    amount %= 10000000
    lakh = amount // 100000
    amount %= 100000
    thousand = amount // 1000
    amount %= 1000
    hundred = amount // 100
    amount %= 100

    if crore > 0:
        parts.append(convert_less_than_thousand(crore) + ' Crore')
    if lakh > 0:
        parts.append(convert_less_than_thousand(lakh) + ' Lakh')
    if thousand > 0:
        parts.append(convert_less_than_thousand(thousand) + ' Thousand')
    if hundred > 0:
        parts.append(convert_less_than_thousand(hundred) + ' Hundred')
    if amount > 0:
        parts.append(convert_less_than_hundred(amount))

    return ' '.join(parts) + ' Rupees Only'