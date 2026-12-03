import { jsPDF } from "jspdf";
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
  // Scale factor mapping 260x88 vector coordinate box to ~54mm x 18mm on PDF
  const s = 0.21;
  const ox = rightX - 250 * s;
  const oy = baseY - 76 * s;

  const px = (x: number) => ox + x * s;
  const py = (y: number) => oy + y * s;

  doc.setDrawColor(inkRgb[0], inkRgb[1], inkRgb[2]);
  doc.setLineWidth(0.72);
  doc.setLineCap("round");
  doc.setLineJoin("round");

  // 1. Capital 'B' vertical stem
  doc.line(px(28), py(14), px(28), py(66));

  // 2. Capital 'B' upper & lower loops (smooth cubic Bezier curves)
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

  // 3. Cursive body ("rian"), tall 'd' ascender loop, and terminal sweep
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

  // 4. Crisp horizontal underline bar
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

export function downloadCertificatePDF(cert: CertificateData, verifyUrl: string) {
  const doc = new jsPDF({
    orientation: "landscape",
    unit: "mm",
    format: "a4",
  });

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

  drawAcademyEmblem(doc, w / 2, 27, 0.9);

  doc.setTextColor(16, 185, 129);
  doc.setFont("helvetica", "bold");
  doc.setFontSize(13);
  doc.text(cert.academy_name.toUpperCase(), w / 2, 43, { align: "center" });

  doc.setTextColor(148, 163, 184);
  doc.setFont("courier", "bold");
  doc.setFontSize(8.5);
  doc.text("GLOBAL PRACTICAL NETWORKING & CYBERSECURITY CREDENTIAL", w / 2, 48.5, { align: "center" });

  doc.setTextColor(248, 250, 252);
  doc.setFont("times", "bold");
  doc.setFontSize(30);
  doc.text("Certificate of Completion", w / 2, 65, { align: "center" });

  doc.setTextColor(148, 163, 184);
  doc.setFont("times", "italic");
  doc.setFontSize(13);
  doc.text("This is to certify that", w / 2, 76, { align: "center" });

  doc.setTextColor(52, 211, 153);
  doc.setFont("times", "bold");
  doc.setFontSize(28);
  doc.text(cert.recipient_name, w / 2, 91, { align: "center" });

  doc.setDrawColor(16, 185, 129);
  doc.setLineWidth(0.5);
  doc.line(72, 95, w - 72, 95);

  doc.setTextColor(203, 213, 225);
  doc.setFont("helvetica", "normal");
  doc.setFontSize(11.5);
  const subtitle =
    cert.credential_type === "course"
      ? "has successfully completed all curriculum modules and practical assessments for"
      : "has successfully completed and passed the live practical hands-on lab assessment";
  doc.text(subtitle, w / 2, 105, { align: "center" });

  doc.setTextColor(255, 255, 255);
  doc.setFont("helvetica", "bold");
  doc.setFontSize(17);
  doc.text(cert.credential_title, w / 2, 116, { align: "center" });

  doc.setFillColor(30, 41, 59);
  doc.setDrawColor(251, 191, 36);
  doc.setLineWidth(0.35);
  doc.roundedRect(86, 122, w - 172, 9, 2, 2, "FD");
  doc.setTextColor(251, 191, 36);
  doc.setFont("courier", "bold");
  doc.setFontSize(9.5);
  doc.text(
    `TRACK: ${cert.category.toUpperCase()}   •   VERIFIED SCORE: ${cert.score}/${cert.max_points} PTS`,
    w / 2,
    127.8,
    { align: "center" }
  );

  const issuedDate = cert.issued_at
    ? new Date(cert.issued_at).toLocaleDateString("en-US", {
        year: "numeric",
        month: "long",
        day: "numeric",
      })
    : new Date().toLocaleDateString("en-US", { year: "numeric", month: "long", day: "numeric" });

  doc.setTextColor(248, 250, 252);
  doc.setFont("helvetica", "bold");
  doc.setFontSize(11.5);
  doc.text(issuedDate, 26, 162);

  doc.setDrawColor(71, 85, 105);
  doc.setLineWidth(0.4);
  doc.line(26, 165, 92, 165);

  doc.setTextColor(148, 163, 184);
  doc.setFont("helvetica", "normal");
  doc.setFontSize(9);
  doc.text("Date Issued", 26, 170.5);

  doc.setTextColor(16, 185, 129);
  doc.setFont("courier", "bold");
  doc.setFontSize(9);
  doc.text(`Credential ID: ${cert.certificate_number}`, 26, 179);

  doc.setTextColor(100, 116, 139);
  doc.setFont("courier", "normal");
  doc.setFontSize(7.5);
  doc.textWithLink(`Verify: ${verifyUrl}`, 26, 184.5, { url: verifyUrl });

  doc.setFillColor(6, 78, 59);
  doc.setDrawColor(251, 191, 36);
  doc.setLineWidth(0.9);
  doc.circle(w / 2, 166, 14, "FD");
  doc.setDrawColor(52, 211, 153);
  doc.setLineWidth(0.35);
  doc.circle(w / 2, 166, 11.5, "S");

  doc.setTextColor(251, 191, 36);
  doc.setFont("helvetica", "bold");
  doc.setFontSize(8);
  doc.text("VERIFIED", w / 2, 164.8, { align: "center" });
  doc.setTextColor(209, 250, 229);
  doc.setFontSize(6.5);
  doc.text("OFFICIAL SEAL", w / 2, 169.2, { align: "center" });

  // Bottom-Left: Lead Instructor Sign-Off
  const leftMargin = 26;
  const instructorName = cert.instructor_name || "Prof. Brian David Amai";
  const instructorRole = cert.instructor_role || "Lead Instructor";

  drawInstructorSignature(doc, leftMargin, 163.5, instructorName);

  doc.setTextColor(248, 250, 252);
  doc.setFont("helvetica", "bold");
  doc.setFontSize(11);
  doc.text(instructorName, leftMargin, 169.5, { align: "left" });

  doc.setTextColor(16, 185, 129);
  doc.setFont("helvetica", "bold");
  doc.setFontSize(9);
  doc.text(instructorRole, leftMargin, 175, { align: "left" });

  // Bottom-Right: Office of the Academic Director Sign-Off (Option B)
  const rightMargin = w - 26;
  drawDirectorSignature(doc, rightMargin, 161);

  doc.setTextColor(248, 250, 252);
  doc.setFont("helvetica", "bold");
  doc.setFontSize(11);
  doc.text(cert.issuer_name || "Office of the Academic Director", rightMargin, 169.5, { align: "right" });

  doc.setTextColor(16, 185, 129);
  doc.setFont("helvetica", "bold");
  doc.setFontSize(9);
  doc.text(cert.academy_name || "CyberRange Learning Center", rightMargin, 175, { align: "right" });

  const safeName = cert.recipient_name.replace(/\s+/g, "_");
  doc.save(`${cert.certificate_number}-${safeName}.pdf`);
}

export function downloadTranscriptPDF(transcript: any) {
  const doc = new jsPDF({
    orientation: "portrait",
    unit: "mm",
    format: "a4",
  });

  const w = doc.internal.pageSize.getWidth();
  const h = doc.internal.pageSize.getHeight();

  doc.setFillColor(2, 6, 23);
  doc.rect(0, 0, w, 42, "F");

  drawAcademyEmblem(doc, 22, 21, 0.85);

  doc.setTextColor(16, 185, 129);
  doc.setFont("helvetica", "bold");
  doc.setFontSize(15);
  doc.text((transcript.academy?.name || "CyberRange Learning Center").toUpperCase(), 38, 18);

  doc.setTextColor(248, 250, 252);
  doc.setFont("helvetica", "bold");
  doc.setFontSize(11);
  doc.text("OFFICIAL ACADEMIC & PRACTICAL LAB TRANSCRIPT", 38, 25);

  doc.setTextColor(148, 163, 184);
  doc.setFont("courier", "normal");
  doc.setFontSize(8.5);
  doc.text(`Generated: ${new Date().toLocaleDateString("en-US", { year: "numeric", month: "long", day: "numeric" })}`, 38, 31.5);

  doc.setFillColor(248, 250, 252);
  doc.setDrawColor(203, 213, 225);
  doc.roundedRect(14, 48, w - 28, 26, 2, 2, "FD");

  doc.setTextColor(15, 23, 42);
  doc.setFont("helvetica", "bold");
  doc.setFontSize(10);
  doc.text(`Student Name: ${transcript.student?.full_name || ""}`, 20, 56);
  doc.setFont("helvetica", "normal");
  doc.setFontSize(9.5);
  doc.text(`Email: ${transcript.student?.email || ""}`, 20, 62.5);
  doc.text(`Region: ${transcript.student?.country || "Global"}`, 20, 68.5);

  doc.setFont("helvetica", "bold");
  doc.text(`Total XP Earned: ${transcript.student?.xp_points ?? 0} XP`, w - 20, 56, { align: "right" });
  doc.text(`Certificates Issued: ${transcript.certificates?.length ?? 0}`, w - 20, 62.5, { align: "right" });
  doc.text(`Modules Attempted: ${transcript.records?.length ?? 0}`, w - 20, 68.5, { align: "right" });

  let y = 84;
  doc.setFillColor(15, 23, 42);
  doc.rect(14, y, w - 28, 8, "F");
  doc.setTextColor(255, 255, 255);
  doc.setFont("helvetica", "bold");
  doc.setFontSize(8.5);
  doc.text("MODULE / LAB TITLE", 17, y + 5.5);
  doc.text("TRACK", 108, y + 5.5);
  doc.text("SCORE", 136, y + 5.5);
  doc.text("CREDENTIAL ID", 158, y + 5.5);

  y += 12;
  doc.setFont("helvetica", "normal");

  const records = transcript.records || [];
  for (const r of records) {
    if (y > h - 48) {
      doc.addPage();
      y = 20;
    }
    doc.setTextColor(15, 23, 42);
    doc.setFont("helvetica", "bold");
    doc.setFontSize(8.5);
    const titleLines = doc.splitTextToSize(r.title, 86);
    doc.text(titleLines, 17, y);

    doc.setFont("helvetica", "normal");
    doc.text(String(r.category || "").toUpperCase(), 108, y);
    doc.text(`${r.score}/${r.max_points}`, 136, y);

    if (r.certificate_number) {
      doc.setTextColor(5, 150, 105);
      doc.setFont("courier", "bold");
      doc.text(r.certificate_number, 158, y);
    } else {
      doc.setTextColor(100, 116, 139);
      doc.setFont("helvetica", "italic");
      doc.text("In Progress", 158, y);
    }

    const rowHeight = Math.max(7, titleLines.length * 4.5 + 2);
    doc.setDrawColor(226, 232, 240);
    doc.line(14, y + rowHeight - 2, w - 14, y + rowHeight - 2);
    y += rowHeight + 2;
  }

  const signY = Math.max(y + 22, h - 34);
  drawDirectorSignature(doc, w - 16, signY - 2, [15, 23, 42], [5, 150, 105]);

  doc.setTextColor(15, 23, 42);
  doc.setFont("helvetica", "bold");
  doc.setFontSize(10);
  doc.text(transcript.academy?.issuer_name || "Brian David Amai", w - 16, signY + 5, { align: "right" });

  doc.setTextColor(5, 150, 105);
  doc.setFontSize(8.5);
  doc.text(
    `${transcript.academy?.issuer_role || "Founder & Director"}, ${transcript.academy?.name || "CyberRange Learning Center"}`,
    w - 16,
    signY + 10,
    { align: "right" }
  );

  doc.setTextColor(100, 116, 139);
  doc.setFont("helvetica", "normal");
  doc.setFontSize(8);
  doc.text("This official transcript is electronically verified by CyberRange Learning Center.", 16, signY + 5);

  const safeStudent = (transcript.student?.full_name || "Student").replace(/\s+/g, "_");
  doc.save(`CyberRange-Learning-Center-Transcript-${safeStudent}.pdf`);
}
