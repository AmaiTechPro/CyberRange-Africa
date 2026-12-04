import { jsPDF } from "jspdf";
import QRCode from "qrcode";
import type { CertificateData } from "@/components/CertificateModal";

function drawAcademyEmblem(doc: jsPDF, cx: number, cy: number, scale = 1) {
  doc.setFillColor(2, 6, 23);
  doc.setDrawColor(16, 185, 129);
  doc.setLineWidth(0.9 * scale);
  doc.roundedRect(cx - 10 * scale, cy - 10 * scale, 20 * scale, 20 * scale, 4 * scale, 4 * scale, "FD");
  doc.setDrawColor(251, 191, 36);
  doc.setLineWidth(0.5 * scale);
  doc.circle(cx, cy, 6.2 * scale, "S");
  doc.setDrawColor(52, 211, 153);
  doc.setLineWidth(0.6 * scale);
  doc.line(cx, cy - 3.6 * scale, cx - 3.4 * scale, cy + 2.6 * scale);
  doc.line(cx, cy - 3.6 * scale, cx + 3.4 * scale, cy + 2.6 * scale);
  doc.line(cx - 3.4 * scale, cy + 2.6 * scale, cx + 3.4 * scale, cy + 2.6 * scale);
  doc.setFillColor(251, 191, 36);
  doc.circle(cx, cy - 3.6 * scale, 1.1 * scale, "F");
  doc.setFillColor(16, 185, 129);
  doc.circle(cx - 3.4 * scale, cy + 2.6 * scale, 1.0 * scale, "F");
  doc.circle(cx + 3.4 * scale, cy + 2.6 * scale, 1.0 * scale, "F");
}

function drawDirectorSignature(
  doc: jsPDF,
  rightX: number,
  baseY: number,
  inkRgb: [number, number, number] = [248, 250, 252],
  accentRgb: [number, number, number] = [16, 185, 129]
) {
  const s = 0.21;
  const ox = rightX - 250 * s;
  const oy = baseY - 76 * s;
  const px = (x: number) => ox + x * s;
  const py = (y: number) => oy + y * s;
  doc.setDrawColor(inkRgb[0], inkRgb[1], inkRgb[2]);
  doc.setLineWidth(0.72);
  doc.setLineCap("round");
  doc.setLineJoin("round");
  doc.line(px(28), py(14), px(28), py(66));
  doc.lines(
    [
      [24 * s, -5 * s, 44 * s, 7 * s, 28 * s, 20 * s],
      [-10 * s, 7 * s, -24 * s, 5 * s, -24 * s, 5 * s],
      [24 * s, -3 * s, 46 * s, 8 * s, 26 * s, 22 * s],
      [-12 * s, 7 * s, -28 * s, 3 * s, -26 * s, -1 * s],
    ],
    px(24),
    py(16),
    [1, 1],
    "S"
  );
  doc.lines(
    [
      [8 * s, -13 * s, 14 * s, 2 * s, 20 * s, -1 * s],
      [6 * s, -3 * s, 10 * s, -11 * s, 14 * s, 0 * s],
      [4 * s, 6 * s, 10 * s, -10 * s, 15 * s, 0 * s],
      [5 * s, 6 * s, 11 * s, -10 * s, 17 * s, 0 * s],
      [5 * s, 5 * s, 14 * s, 0 * s, 26 * s, -13 * s],
      [10 * s, -12 * s, 10 * s, -30 * s, 4 * s, -29 * s],
      [-6 * s, 1 * s, -6 * s, 32 * s, 1 * s, 44 * s],
      [5 * s, 7 * s, 17 * s, 1 * s, 27 * s, -9 * s],
      [7 * s, -7 * s, 11 * s, 7 * s, 18 * s, 6 * s],
      [8 * s, -1 * s, 18 * s, -10 * s, 28 * s, -13 * s],
      [8 * s, -2 * s, 14 * s, 4 * s, 20 * s, 2 * s],
    ],
    px(54),
    py(56),
    [1, 1],
    "S"
  );
  doc.setDrawColor(accentRgb[0], accentRgb[1], accentRgb[2]);
  doc.setLineWidth(0.5);
  doc.line(px(20), py(75), px(198), py(74));
}

function drawInstructorSignature(
  doc: jsPDF,
  leftX: number,
  baseY: number,
  instructorName: string,
  inkRgb: [number, number, number] = [248, 250, 252],
  accentRgb: [number, number, number] = [16, 185, 129]
) {
  let h = 2166136261;
  for (let i = 0; i < instructorName.length; i++) {
    h ^= instructorName.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  let s = h >>> 0;
  const parts = instructorName.trim().split(/\s+/);
  doc.setDrawColor(inkRgb[0], inkRgb[1], inkRgb[2]);
  doc.setLineWidth(0.65);
  doc.setLineCap("round");
  doc.setLineJoin("round");
  let x = leftX + 2;
  const lineY = baseY - 3.2;
  parts.forEach((word, wIdx) => {
    s = (s * 1664525 + 1013904223) >>> 0;
    const capH = 5.5 + (s % 3);
    const capW = 3.2 + ((s >> 4) % 2);
    doc.lines(
      [
        [-0.8, -capH, capW, -capH - 0.8, capW * 0.65, -capH * 0.45],
        [-capW * 0.45, capH * 0.2, capW * 0.4, capH * 0.25, capW * 0.35, capH * 0.45],
      ],
      x,
      lineY,
      [1, 1],
      "S"
    );
    x += capW + 1.0;
    const steps = Math.min(Math.max(word.length - 1, 2), 6);
    for (let i = 0; i < steps; i++) {
      s = (s * 1664525 + 1013904223) >>> 0;
      const isAsc = (word.charCodeAt(i + 1) || 97) % 5 === 0;
      const peak = isAsc ? -(4.8 + (s % 2)) : -(2.2 + (s % 2));
      const dx = 1.9 + ((s >> 3) % 1.2);
      if (x + dx > leftX + 54) break;
      doc.lines([[dx * 0.35, peak, dx * 0.7, peak - 0.4, dx, 0]], x, lineY, [1, 1], "S");
      x += dx;
    }
    if (wIdx < parts.length - 1 && x < leftX + 48) x += 1.8;
  });
  const endX = Math.min(x + 4.5, leftX + 56);
  doc.lines([[2.2, -1.6, 4.5, -2.2]], Math.max(x - 2, leftX + 10), lineY + 0.8, [1, 1], "S");
  doc.setDrawColor(accentRgb[0], accentRgb[1], accentRgb[2]);
  doc.setLineWidth(0.48);
  doc.line(leftX, baseY, Math.max(endX, leftX + 46), baseY);
}

export async function downloadCertificatePDF(cert: CertificateData, verifyUrl: string) {
  if (cert.is_unlocked === false) return;
  const doc = new jsPDF({ orientation: "landscape", unit: "mm", format: "a4" });
  const w = doc.internal.pageSize.getWidth();
  const h = doc.internal.pageSize.getHeight();

  doc.setFillColor(2, 6, 23);
  doc.rect(0, 0, w, h, "F");
  doc.setFillColor(15, 23, 42);
  doc.roundedRect(10, 10, w - 20, h - 20, 3, 3, "F");
  doc.setDrawColor(16, 185, 129);
  doc.setLineWidth(1.2);
  doc.rect(10, 10, w - 20, h - 20);
  doc.setDrawColor(251, 191, 36);
  doc.setLineWidth(0.4);
  doc.rect(13.5, 13.5, w - 27, h - 27);

  drawAcademyEmblem(doc, w / 2, 26, 0.88);
  doc.setTextColor(16, 185, 129);
  doc.setFont("helvetica", "bold");
  doc.setFontSize(12.5);
  doc.text(cert.academy_name.toUpperCase(), w / 2, 41.5, { align: "center" });

  doc.setTextColor(148, 163, 184);
  doc.setFont("courier", "bold");
  doc.setFontSize(8.5);
  doc.text("GLOBAL PRACTICAL NETWORKING & CYBERSECURITY CREDENTIAL", w / 2, 47, { align: "center" });

  doc.setTextColor(248, 250, 252);
  doc.setFont("times", "bold");
  doc.setFontSize(29);
  doc.text("Certificate of Completion", w / 2, 63, { align: "center" });

  doc.setTextColor(148, 163, 184);
  doc.setFont("times", "italic");
  doc.setFontSize(13);
  doc.text("This is to certify that", w / 2, 73.5, { align: "center" });

  doc.setTextColor(52, 211, 153);
  doc.setFont("times", "bold");
  doc.setFontSize(27);
  doc.text(cert.recipient_name, w / 2, 88, { align: "center" });

  doc.setDrawColor(16, 185, 129);
  doc.setLineWidth(0.5);
  doc.line(72, 92, w - 72, 92);

  doc.setTextColor(203, 213, 225);
  doc.setFont("helvetica", "normal");
  doc.setFontSize(11);
  const subtitle =
    cert.credential_type === "course"
      ? "has successfully completed all curriculum modules and practical assessments for"
      : "has successfully completed and passed the live practical hands-on lab assessment";
  doc.text(subtitle, w / 2, 101.5, { align: "center" });

  doc.setTextColor(255, 255, 255);
  doc.setFont("helvetica", "bold");
  doc.setFontSize(16.5);
  doc.text(cert.credential_title, w / 2, 112, { align: "center" });

  doc.setFillColor(30, 41, 59);
  doc.setDrawColor(251, 191, 36);
  doc.setLineWidth(0.35);
  doc.roundedRect(84, 118, w - 168, 8.8, 2, 2, "FD");
  doc.setTextColor(251, 191, 36);
  doc.setFont("courier", "bold");
  doc.setFontSize(9.5);
  doc.text(
    `TRACK: ${cert.category.toUpperCase()}   •   VERIFIED SCORE: ${cert.score}/${cert.max_points} PTS`,
    w / 2,
    123.7,
    { align: "center" }
  );

  const issuedDate = cert.issued_at
    ? new Date(cert.issued_at).toLocaleDateString("en-US", { year: "numeric", month: "long", day: "numeric" })
    : new Date().toLocaleDateString("en-US", { year: "numeric", month: "long", day: "numeric" });

  const leftMargin = 26;
  const instructorName = cert.instructor_name || "Prof. Brian David Amai";
  const instructorRole = cert.instructor_role || "Lead Instructor";
  drawInstructorSignature(doc, leftMargin, 158, instructorName);
  doc.setTextColor(248, 250, 252);
  doc.setFont("helvetica", "bold");
  doc.setFontSize(10.5);
  doc.text(instructorName, leftMargin, 164);
  doc.setTextColor(16, 185, 129);
  doc.setFontSize(8.8);
  doc.text(instructorRole, leftMargin, 169.5);
  doc.setTextColor(148, 163, 184);
  doc.setFont("courier", "normal");
  doc.setFontSize(8);
  doc.text(`Issued: ${issuedDate}`, leftMargin, 176);
  doc.setTextColor(52, 211, 153);
  doc.text(`Credential ID: ${cert.certificate_number}`, leftMargin, 181.5);

  try {
    const qrDataUrl = await QRCode.toDataURL(verifyUrl, {
      margin: 1,
      width: 180,
      color: { dark: "#020617", light: "#ffffff" },
    });
    doc.setFillColor(255, 255, 255);
    doc.setDrawColor(251, 191, 36);
    doc.setLineWidth(0.6);
    doc.roundedRect(w / 2 - 13, 146, 26, 26, 2, 2, "FD");
    doc.addImage(qrDataUrl, "PNG", w / 2 - 11.5, 147.5, 23, 23);
    doc.setTextColor(148, 163, 184);
    doc.setFont("courier", "bold");
    doc.setFontSize(7);
    doc.text("SCAN TO VERIFY", w / 2, 177.5, { align: "center" });
    doc.setFont("courier", "normal");
    doc.setFontSize(6.8);
    doc.textWithLink(verifyUrl, w / 2, 182.5, { align: "center", url: verifyUrl });
  } catch {
    doc.setTextColor(251, 191, 36);
    doc.setFontSize(8);
    doc.text(`Verify: ${verifyUrl}`, w / 2, 178, { align: "center" });
  }

  const rightMargin = w - 26;
  drawDirectorSignature(doc, rightMargin, 156);
  doc.setTextColor(248, 250, 252);
  doc.setFont("helvetica", "bold");
  doc.setFontSize(10.5);
  doc.text(cert.issuer_name || "Office of the Academic Director", rightMargin, 164, { align: "right" });
  doc.setTextColor(16, 185, 129);
  doc.setFontSize(8.8);
  doc.text(cert.academy_name || "CyberRange Learning Center", rightMargin, 169.5, { align: "right" });
  doc.setTextColor(148, 163, 184);
  doc.setFont("helvetica", "normal");
  doc.setFontSize(8);
  doc.text("Official Verification Registry", rightMargin, 176, { align: "right" });

  const safeName = cert.recipient_name.replace(/\s+/g, "_");
  doc.save(`${cert.certificate_number}-${safeName}.pdf`);
}

export function downloadTranscriptPDF(transcript: any) {
  const doc = new jsPDF({ orientation: "portrait", unit: "mm", format: "a4" });
  const w = doc.internal.pageSize.getWidth();
  const h = doc.internal.pageSize.getHeight();

  doc.setFillColor(2, 6, 23);
  doc.rect(0, 0, w, 40, "F");
  drawAcademyEmblem(doc, 22, 20, 0.82);

  doc.setTextColor(16, 185, 129);
  doc.setFont("helvetica", "bold");
  doc.setFontSize(14);
  doc.text((transcript.academy?.name || "CyberRange Learning Center").toUpperCase(), 38, 17);
  doc.setTextColor(248, 250, 252);
  doc.setFontSize(10.5);
  doc.text("LEARNING & PRACTICAL LAB TRANSCRIPT", 38, 23.5);
  doc.setTextColor(148, 163, 184);
  doc.setFont("courier", "normal");
  doc.setFontSize(8.5);
  const genDate = new Date().toLocaleDateString("en-GB", { day: "2-digit", month: "short", year: "numeric" });
  doc.text(`Generated on: ${genDate}`, 38, 30);

  doc.setFillColor(248, 250, 252);
  doc.setDrawColor(203, 213, 225);
  doc.roundedRect(14, 46, w - 28, 26, 2, 2, "FD");
  doc.setTextColor(15, 23, 42);
  doc.setFont("helvetica", "bold");
  doc.setFontSize(11);
  doc.text((transcript.student?.full_name || "STUDENT").toUpperCase(), 20, 54);
  doc.setFont("helvetica", "normal");
  doc.setFontSize(9);
  doc.text(`Email: ${transcript.student?.email || ""}`, 20, 60.5);
  doc.text(`Region: ${transcript.student?.country || "Kenya"}   •   Plan: ${String(transcript.student?.plan_tier || "explorer").toUpperCase()}`, 20, 66.5);

  const unlockedCount = (transcript.certificates || []).filter((c: any) => c.is_unlocked !== false).length;
  doc.setFont("helvetica", "bold");
  doc.text(`Total XP: ${transcript.student?.xp_points ?? 0} XP`, w - 20, 54, { align: "right" });
  doc.text(`Official Credentials: ${unlockedCount}`, w - 20, 60.5, { align: "right" });
  doc.text(`Assessments Logged: ${transcript.records?.length ?? 0}`, w - 20, 66.5, { align: "right" });

  let y = 80;
  const records: any[] = transcript.records || [];
  const grouped: Record<string, any[]> = {};
  for (const r of records) {
    const key = String(r.category || "general").toUpperCase();
    if (!grouped[key]) grouped[key] = [];
    grouped[key].push(r);
  }

  for (const [domain, items] of Object.entries(grouped)) {
    if (y > h - 55) {
      doc.addPage();
      y = 20;
    }
    doc.setFillColor(16, 185, 129);
    doc.rect(14, y, 2.5, 6, "F");
    doc.setTextColor(15, 23, 42);
    doc.setFont("helvetica", "bold");
    doc.setFontSize(10.5);
    doc.text(`${domain} TRACK (${items.length})`, 19, y + 4.8);
    y += 9;

    doc.setFillColor(15, 23, 42);
    doc.rect(14, y, w - 28, 7.5, "F");
    doc.setTextColor(255, 255, 255);
    doc.setFontSize(7.8);
    doc.text("COURSE / LAB NAME", 17, y + 5);
    doc.text("DATES (START / END)", 90, y + 5);
    doc.text("INSTRUCTOR", 132, y + 5);
    doc.text("SCORE", 163, y + 5);
    doc.text("CREDENTIAL", 179, y + 5);
    y += 11;

    for (const r of items) {
      if (y > h - 42) {
        doc.addPage();
        y = 20;
      }
      doc.setTextColor(15, 23, 42);
      doc.setFont("helvetica", "bold");
      doc.setFontSize(8.2);
      const titleLines = doc.splitTextToSize(r.title, 70);
      doc.text(titleLines, 17, y);

      doc.setFont("helvetica", "normal");
      doc.setFontSize(7.5);
      const sDate = r.started_at ? new Date(r.started_at).toLocaleDateString("en-GB", { day: "2-digit", month: "short", year: "2-digit" }) : "—";
      const cDate = r.completed_at ? new Date(r.completed_at).toLocaleDateString("en-GB", { day: "2-digit", month: "short", year: "2-digit" }) : "—";
      doc.text(`${sDate} / ${cDate}`, 90, y);

      const instLines = doc.splitTextToSize(r.instructor_name || "Prof. Brian David Amai", 28);
      doc.text(instLines, 132, y);

      doc.setFont("courier", "bold");
      doc.text(`${r.score}/${r.max_points}`, 163, y);

      if (r.certificate_number && r.is_unlocked) {
        doc.setTextColor(5, 150, 105);
        doc.text("Issued", 179, y);
        doc.setFontSize(6.5);
        doc.text(r.certificate_number, 179, y + 3.5);
      } else if (r.certificate_number) {
        doc.setTextColor(180, 83, 9);
        doc.setFont("helvetica", "bold");
        doc.text("Preview", 179, y);
      } else {
        doc.setTextColor(100, 116, 139);
        doc.setFont("helvetica", "italic");
        doc.text("In Prog", 179, y);
      }

      const rowH = Math.max(8, Math.max(titleLines.length, instLines.length) * 4.2 + 2.5);
      doc.setDrawColor(226, 232, 240);
      doc.line(14, y + rowH - 2, w - 14, y + rowH - 2);
      y += rowH + 1.5;
    }
    y += 4;
  }

  const signY = Math.max(y + 18, h - 32);
  drawDirectorSignature(doc, w - 16, signY - 2, [15, 23, 42], [5, 150, 105]);
  doc.setTextColor(15, 23, 42);
  doc.setFont("helvetica", "bold");
  doc.setFontSize(9.5);
  doc.text(transcript.academy?.issuer_name || "Office of the Academic Director", w - 16, signY + 5, { align: "right" });
  doc.setTextColor(5, 150, 105);
  doc.setFontSize(8.2);
  doc.text(transcript.academy?.name || "CyberRange Learning Center", w - 16, signY + 10, { align: "right" });
  doc.setTextColor(100, 116, 139);
  doc.setFont("helvetica", "normal");
  doc.setFontSize(7.8);
  doc.text("Electronically verified academic record • CyberRange Learning Center", 16, signY + 5);

  const safeStudent = (transcript.student?.full_name || "Student").replace(/\s+/g, "_");
  doc.save(`CyberRange-Transcript-${safeStudent}.pdf`);
}
