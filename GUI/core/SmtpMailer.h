#ifndef STUDYPILOT_SMTP_MAILER_H
#define STUDYPILOT_SMTP_MAILER_H

#include <string>
#include <fstream>
#include <sstream>
#include <iostream>
#include <cstdio>
#include <cstdlib>
#include <ctime>
#include <atomic>
#ifdef _WIN32
#include <process.h>
#endif

namespace sp {

inline std::string psEscapeSingle(const std::string& s) {
    std::string out;
    out.reserve(s.size());
    for (size_t i = 0; i < s.size(); ++i) {
        if (s[i] == '\'') out += "''";
        else out.push_back(s[i]);
    }
    return out;
}

// Shared, concurrency-safe SMTP sender (unique temp files + env-var-first credentials).
inline bool sendSmtpEmail(const std::string& fallbackUser,
                          const std::string& fallbackPass,
                          const std::string& toEmail,
                          const std::string& subject,
                          const std::string& body,
                          const std::string& prefix = "sp") {
    const char* envUser = std::getenv("SP_GMAIL_USER");
    const char* envPass = std::getenv("SP_GMAIL_APP_PASS");
    const std::string smtpUser = (envUser && envUser[0]) ? std::string(envUser) : fallbackUser;
    const std::string smtpPass = (envPass && envPass[0]) ? std::string(envPass) : fallbackPass;

    static std::atomic<unsigned long> mailSeq(0);
    unsigned long seq = ++mailSeq;
#ifdef _WIN32
    long pid = static_cast<long>(_getpid());
#else
    long pid = static_cast<long>(std::time(nullptr));
#endif
    std::string tag = prefix + "_" + std::to_string(pid) + "_" +
                      std::to_string(static_cast<long>(std::time(nullptr))) + "_" +
                      std::to_string(seq);

    const char* tmp = std::getenv("TEMP");
    std::string tempDir = (tmp ? std::string(tmp) : "C:\\Windows\\Temp");
    std::string psPath = tempDir + "\\sp_mail_" + tag + ".ps1";
    std::string bodyPath = tempDir + "\\sp_body_" + tag + ".txt";
    std::string logPath = tempDir + "\\sp_log_" + tag + ".txt";

    std::ofstream bodyFile(bodyPath.c_str(), std::ios::binary);
    if (!bodyFile.is_open()) {
        std::cerr << "[Email] Cannot write to temp folder: " << tempDir << "\n";
        return false;
    }
    bodyFile << "\xEF\xBB\xBF" << body;
    bodyFile.close();

    std::ofstream ps(psPath.c_str(), std::ios::binary);
    if (!ps.is_open()) {
        std::cerr << "[Email] Cannot create PS script at: " << psPath << "\n";
        std::remove(bodyPath.c_str());
        return false;
    }
    ps << "\xEF\xBB\xBF";
    ps << "try {\n";
    ps << "    $pass = ConvertTo-SecureString '" << psEscapeSingle(smtpPass) << "' -AsPlainText -Force\n";
    ps << "    $cred = New-Object System.Management.Automation.PSCredential('"
       << psEscapeSingle(smtpUser) << "', $pass)\n";
    ps << "    $body = Get-Content -Path '" << psEscapeSingle(bodyPath) << "' -Raw -Encoding UTF8\n";
    ps << "    $params = @{\n";
    ps << "        SmtpServer = 'smtp.gmail.com'\n";
    ps << "        Port       = 587\n";
    ps << "        UseSsl     = $true\n";
    ps << "        Credential = $cred\n";
    ps << "        From       = '" << psEscapeSingle(smtpUser) << "'\n";
    ps << "        To         = '" << psEscapeSingle(toEmail) << "'\n";
    ps << "        Subject    = '" << psEscapeSingle(subject) << "'\n";
    ps << "        Body       = $body\n";
    ps << "        Encoding   = [System.Text.Encoding]::UTF8\n";
    ps << "    }\n";
    ps << "    Send-MailMessage @params\n";
    ps << "    Write-Output 'SUCCESS'\n";
    ps << "} catch {\n";
    ps << "    Write-Output \"PSERROR: $($_.Exception.Message)\"\n";
    ps << "    exit 1\n";
    ps << "}\n";
    ps.close();

    std::string cmd = "powershell.exe -NonInteractive -ExecutionPolicy Bypass"
                      " -File \"" + psPath + "\""
                      " > \"" + logPath + "\" 2>&1";
    int ret = std::system(cmd.c_str());

    std::string psOutput;
    std::ifstream log(logPath.c_str());
    if (log.is_open()) {
        std::string line;
        while (std::getline(log, line)) psOutput += line + "\n";
        log.close();
    }

    std::remove(psPath.c_str());
    std::remove(logPath.c_str());
    std::remove(bodyPath.c_str());

    if (ret != 0 || psOutput.find("PSERROR") != std::string::npos) {
        std::cerr << "\n[Email] FAILED.\n" << psOutput;
        return false;
    }
    std::cout << "[Email] Sent successfully to " << toEmail << "\n";
    return true;
}

} // namespace sp

#endif
