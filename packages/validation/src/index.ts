export const ALLOWED_UPLOAD_MIME_TYPES = [
  "application/pdf",
  "image/jpeg",
  "image/png",
] as const;

export const ALLOWED_UPLOAD_EXTENSIONS = [".pdf", ".jpg", ".jpeg", ".png"] as const;

export const MAX_UPLOAD_SIZE_BYTES = 25 * 1024 * 1024;

export function isValidEmail(email: string): boolean {
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim());
}

export function isStrongPassword(password: string): { valid: boolean; reason?: string } {
  if (password.length < 10) return { valid: false, reason: "Minimum 10 characters required." };
  if (!/[A-Z]/.test(password)) return { valid: false, reason: "Include an uppercase letter." };
  if (!/[a-z]/.test(password)) return { valid: false, reason: "Include a lowercase letter." };
  if (!/[0-9]/.test(password)) return { valid: false, reason: "Include a number." };
  if (!/[^A-Za-z0-9]/.test(password)) return { valid: false, reason: "Include a special character." };
  return { valid: true };
}

export function validateUploadFile(file: { name: string; size: number; type: string }): {
  valid: boolean;
  error?: string;
} {
  const lowerName = file.name.toLowerCase();
  const hasAllowedExt = ALLOWED_UPLOAD_EXTENSIONS.some((ext) => lowerName.endsWith(ext));
  if (!hasAllowedExt) {
    return { valid: false, error: "Only PDF, JPG, JPEG, and PNG files are allowed." };
  }
  if (file.type && !ALLOWED_UPLOAD_MIME_TYPES.includes(file.type as (typeof ALLOWED_UPLOAD_MIME_TYPES)[number])) {
    return { valid: false, error: "Unsupported MIME type for medical record upload." };
  }
  if (file.size <= 0 || file.size > MAX_UPLOAD_SIZE_BYTES) {
    return { valid: false, error: "File size must be between 1 byte and 25 MB." };
  }
  return { valid: true };
}

export function isValidIndianPhone(phone: string): boolean {
  return /^(\+91[\s-]?)?[6-9]\d{9}$/.test(phone.trim());
}
