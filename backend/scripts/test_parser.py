"""Parser unit tests - no PaddleOCR inference required."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ocr.parser import parse_document


def test_clean_documents() -> None:
    aadhaar = parse_document(
        "aadhaar",
        """
        Government of India
        Name: RAHUL KUMAR SHARMA
        DOB: 15/08/1995
        Address: 42 MG Road,
        Bengaluru, Karnataka - 560001
        1234 5678 9012
        """,
    )
    assert aadhaar.name == "RAHUL KUMAR SHARMA"
    assert aadhaar.dob == "15/08/1995"
    assert aadhaar.address == "42 MG Road, Bengaluru, Karnataka - 560001"
    assert aadhaar.aadhaar_number == "1234 5678 9012"

    pan = parse_document(
        "pan",
        """
        INCOME TAX DEPARTMENT
        Name: RAHUL KUMAR SHARMA
        Permanent Account Number
        ABCDE1234F
        Date of Birth: 15/08/1995
        """,
    )
    assert pan.name == "RAHUL KUMAR SHARMA"
    assert pan.pan_number == "ABCDE1234F"
    assert pan.dob == "15/08/1995"

    matric = parse_document(
        "matric_certificate",
        """
        Secondary School Examination Class X Marksheet
        Central Board of Secondary Education
        Name: RAHUL KUMAR SHARMA
        Roll No: 22104567
        School Name: Delhi Public School
        Year: 2011
        Percentage: 86.5%
        """,
    )
    assert matric.document_type == "matric_certificate"
    assert matric.name == "RAHUL KUMAR SHARMA"
    assert matric.roll_number == "22104567"
    assert matric.school_name == "Delhi Public School"
    assert matric.passing_year == "2011"
    assert matric.percentage == "86.5%"


def test_common_ocr_errors() -> None:
    aadhaar = parse_document(
        "aadhar",
        """
        Government of lndia
        SAMSIT YADAV
        Date of Birth/D0B: 15/03/2O08
        Male
        Address: S/O: Naveen Kumar Yadav, Nandgaon (1),
        Bhiwani, Haryana - 127O21
        Your Aadhaar No. 6336 3369 346S
        """,
    )
    assert aadhaar.name == "SAMSIT YADAV"
    assert aadhaar.dob == "15/03/2008"
    assert aadhaar.address.endswith("Haryana - 127O21")
    assert aadhaar.aadhaar_number == "6336 3369 3465"

    pan = parse_document(
        "pan_card",
        """
        INCOME TAX DEPARTMENT
        Name - ANITA SHARMA
        Permanent Account Number
        ABCDEI234F
        D0B 07-11-1989
        """,
    )
    assert pan.pan_number == "ABCDE1234F"
    assert pan.dob == "07/11/1989"

    matric = parse_document(
        "10th_matric_certificate",
        """
        Matriculation Certificate
        Applicant's Name: ANITA SHARMA
        Registration Number: RJ/10/77881
        Name of School: Government Girls High School
        Board of Secondary Education Rajasthan
        Passed: 2010
        Grade: A
        """,
    )
    assert matric.name == "ANITA SHARMA"
    assert matric.roll_number == "RJ/10/77881"
    assert matric.school_name == "Government Girls High School"
    assert matric.board_name == "Board Of Secondary Education Rajasthan"
    assert matric.passing_year == "2010"
    assert matric.grade == "A"


def test_reference_cbse_matric_certificate() -> None:
    result = parse_document(
        "matric_certificate",
        """
        CENTRAL BOARD OF SECONDARY EDUCATION
        MARKS STATEMENT CUM CERTIFICATE
        SECONDARY SCHOOL EXAMINATION, 2022
        Regn.No. H122/41738/0016
        This is to certify that SASMIT YADAV
        Roll No. 17140459
        Mother's Name JYOTI
        Father's / Guardian's Name NAVEEN KUMAR YADAV
        Date of Birth 15-03-2008 15TH MARCH TWO THOUSAND EIGHT
        School 41738 - YADUVANSHI SHIKSHA NIKETAN SEC 33 GURUGRAM HRY
        184 ENGLISH LNG & LIT. 080 020 100 ONE HUNDRED A1
        002 HINDI COURSE-A 075 020 095 NINETY FIVE A1
        041 MATHEMATICS STANDARD 071 020 091 NINETY ONE A1
        086 SCIENCE 075 020 095 NINETY FIVE A1
        087 SOCIAL SCIENCE 070 020 090 NINETY A2
        Result PASS
        Dated : 22-07-2022
        """,
    )
    assert result.document_title == "10th Matric Certificate"
    assert result.name == "SASMIT YADAV"
    assert result.roll_number == "17140459"
    assert result.registration_number == "H122/41738/0016"
    assert result.mother_name == "JYOTI"
    assert result.father_name == "NAVEEN KUMAR YADAV"
    assert result.dob == "15/03/2008"
    assert result.school_name == "41738 - YADUVANSHI SHIKHA NIKETAN SEC 33 GURUGRAM HRY" or result.school_name == "41738 - YADUVANSHI SHIKSHA NIKETAN SEC 33 GURUGRAM HRY"
    assert result.board_name == "Central Board Of Secondary Education"
    assert result.passing_year == "2022"
    assert result.result == "PASS"
    assert len(result.subject_results) == 5
    assert result.subject_results[0]["subject"] == "ENGLISH LNG & LIT."
    assert result.subject_results[-1]["grade"] == "A2"


def test_false_positives_are_ignored() -> None:
    result = parse_document(
        "aadhaar",
        """
        Government of India
        Mobile 9876543210
        VID 1234 5678 9012 3456
        DOB: 31/02/2020
        """,
    )
    assert result.name == ""
    assert result.aadhaar_number == ""
    assert result.dob == ""


def test_real_paddle_aadhaar_output() -> None:
    result = parse_document(
        "aadhaar",
        """
        dinue
        AADHAAR
        Government of lndia
        EnrolmentNo.:2017/90299/10487
        9050085514
        Uniquo ldontitication Authty of india
        Sasmit Yaday
        S/O:Naveen Kumar Yadav
        Sssmit Yadav
        Address:
        DstafBirth/D0815/03/2008
        SO:Naveen Kumar Yadav,Nandgson (1)
        Male/MALE
        Bhiwani,
        Haryana127021
        6336 3369 3465
        """,
    )
    assert result.name == "Sasmit Yadav"
    assert result.relationship_name == "Naveen Kumar Yadav"
    assert result.dob == "15/03/2008"
    assert result.address == "SO:Naveen Kumar Yadav, Nandgson (1), Bhiwani, Haryana127021"
    assert result.aadhaar_number == "6336 3369 3465"
    assert result.enrollment_number == "2017/90299/10487"
    assert result.mobile_number == "9050085514"


def test_epan_sample_from_user() -> None:
    result = parse_document(
        "pan",
        """
        INCOME TAX DEPARTMENT
        GOVT. OF INDIA
        e - Permanent Account Number (e-PAN) Card
        CACPY3910P
        Name
        SASMIT YADAV
        Father's name
        NAVEEN KUMAR YADAV
        Date of Birth
        15/03/2008
        Gender
        Male
        Signature Not Verified
        Digitally signed by Income Tax Dept.
        Date: 2026.05.05 09:45:19 IST
        If this card is lost / someone's lost card is found,
        please inform / return to:
        Income Tax PAN Services Unit, Protean eGov Technologies Limited
        1st Floor, Times Tower, Kamala Mills Compound,
        Senapati Bapat Marg, Lower Parel,
        Mumbai 400013
        Tel: 91-20-2721 8080
        """,
    )
    assert result.pan_number == "CACPY3910P"
    assert result.document_title == "e-Permanent Account Number (e-PAN) Card"
    assert result.name == "SASMIT YADAV"
    assert result.father_name == "NAVEEN KUMAR YADAV"
    assert result.dob == "15/03/2008"
    assert result.gender == "Male"
    assert result.verification_status == "Not Verified"
    assert result.signed_by == "Income Tax Dept"
    assert result.date_of_issue == "2026/05/05 09:45:19"
    assert result.address == ""

    noisy = parse_document(
        "pan_card",
        """
        à¤†à¤¯à¤•à¤° à¤µà¤¿à¤­à¤¾à¤— INCOME TAX DEPARTMENT
        e Permanent Account Number e-PAN Card
        CACP Y39IOP
        à¤¨à¤¾à¤® / Name: SASMIT YADAV
        à¤ªà¤¿à¤¤à¤¾ à¤•à¤¾ à¤¨à¤¾à¤® / Father's name: NAVEEN KUMAR YADAV
        à¤œà¤¨à¥à¤® à¤•à¥€ à¤¤à¤¾à¤°à¥€à¤– / Date of Birth: 15/03/2O08
        à¤²à¤¿à¤‚à¤— / Gender: Male
        """,
    )
    assert noisy.pan_number == "CACPY3910P"
    assert noisy.name == "SASMIT YADAV"
    assert noisy.father_name == "NAVEEN KUMAR YADAV"
    assert noisy.dob == "15/03/2008"
    assert noisy.gender == "Male"


def main() -> None:
    test_clean_documents()
    test_common_ocr_errors()
    test_reference_cbse_matric_certificate()
    test_false_positives_are_ignored()
    test_real_paddle_aadhaar_output()
    test_epan_sample_from_user()
    print("Parser verification passed.")


if __name__ == "__main__":
    main()

