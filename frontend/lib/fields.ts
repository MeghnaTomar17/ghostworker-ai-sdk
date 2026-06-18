const FIELD_LABELS: Record<string, string> = {
  document_title: "Document",
  name: "Name",
  mother_name: "Mother's name",
  father_name: "Father's name",
  relationship_name: "Relationship name",
  dob: "Date of birth",
  gender: "Gender",
  aadhaar_number: "Aadhaar number",
  pan_number: "PAN number",
  enrollment_number: "Enrolment number",
  mobile_number: "Mobile number",
  income: "Income",
  roll_number: "Roll number",
  school_name: "School",
  board_name: "Board",
  passing_year: "Passing year",
  percentage: "Percentage",
  marks_obtained: "Marks obtained",
  total_marks: "Total marks",
  marks_summary: "Marks / percentage",
  grade: "Grade",
  result: "Result",
  registration_number: "Registration number",
  subject_results: "Subjects",
  address: "Address",
  date_of_issue: "Date of issue",
  verification_status: "Verification status",
  signed_by: "Signed by",
};

const FIELD_ORDER = [
  "document_title",
  "name",
  "mother_name",
  "father_name",
  "relationship_name",
  "dob",
  "gender",
  "aadhaar_number",
  "pan_number",
  "enrollment_number",
  "mobile_number",
  "roll_number",
  "school_name",
  "board_name",
  "passing_year",
  "percentage",
  "marks_summary",
  "marks_obtained",
  "total_marks",
  "grade",
  "result",
  "registration_number",
  "subject_results",
  "income",
  "address",
  "date_of_issue",
  "verification_status",
  "signed_by",
];

export function fieldLabel(key: string): string {
  return FIELD_LABELS[key] ?? key.replace(/_/g, " ");
}

export function orderedFields(fields: Record<string, unknown>): [string, unknown][] {
  const entries = Object.entries(fields).filter(
    ([key, value]) =>
      key !== "document_type" && value !== null && value !== undefined && value !== ""
  );

  return entries.sort(([left], [right]) => {
    const leftIndex = FIELD_ORDER.indexOf(left);
    const rightIndex = FIELD_ORDER.indexOf(right);
    if (leftIndex === -1 && rightIndex === -1) return left.localeCompare(right);
    if (leftIndex === -1) return 1;
    if (rightIndex === -1) return -1;
    return leftIndex - rightIndex;
  });
}



