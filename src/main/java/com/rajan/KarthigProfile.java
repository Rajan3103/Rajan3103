package com.rajan.developer;

import java.util.List;

/**
 * @author Karthig Rajan S
 * @role   Software Developer | AI Engineer | Data Analyst
 */
public class KarthigProfile implements HighPerformanceEngineer {

    public static final String EDUCATION = "SRM Institute of Science and Technology";
    public static final String DEGREE    = "B.Tech in Computer Science & Engineering (2023 - Present)";
    public static final double CGPA      = 9.09; // Out of 10.0

    public List<String> getCertifications() {
        return List.of(
            "Oracle Cloud Infrastructure AI Foundations Associate (2025)",
            "Lean Six Sigma Yellow Belt — ANEXAS (2025)",
            "IBM Certified Data Analyst (2024)",
            "Microsoft Power BI (2024)",
            "Snowflake SnowPro Core (2024)",
            "MongoDB Basics for Students — MongoDB, Credly badge (2025)",
            "Artificial Intelligence Essentials V2 — Credly badge (2025)"
        );
    }

    public List<String> getCourses() {   // Course-completion certificates
        return List.of(
            "AWS Certified Developer – Associate (prep course) — Infosys Springboard (2026)",
            "Fundamentals of Responsible AI — Infosys Springboard (2025)",
            "Introduction to Artificial Intelligence (AI) — Coursera (2025)",
            "Database Structures and Management with MySQL — Coursera (2025)",
            "Introduction to IoT and Embedded Systems — UC Irvine, Coursera (2025)",
            "Intro to AR/VR/MR/XR: Technologies, Applications & Issues — Coursera (2026)"
        );
    }

    public List<String> getLeadershipHonors() {
        return List.of(
            "President @ Theatrical Club — Orchestrated events for 100+ students",
            "Peer Mentor — Guided junior engineers in AI systems & system design",
            "Varsity Captain — Led college Kabaddi team in inter-college tournaments"
        );
    }

    public String getCurrentStatus() {
        return "Actively seeking Software Developer & AI Engineering Opportunities!";
    }
}
