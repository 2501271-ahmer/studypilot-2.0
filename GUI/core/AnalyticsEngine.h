#ifndef STUDYPILOT_ANALYTICS_ENGINE_H
#define STUDYPILOT_ANALYTICS_ENGINE_H

#include <string>
#include <vector>
#include <map>
#include <cmath>
#include <algorithm>

namespace sp {

struct TaskMetricInput {
    int id;
    std::string courseID;
    std::string title;
    std::string deadline;
    int daysLeft;
    double estimatedHours;
    double remainingHours;
    int difficulty;   // 1..3
    int creditHours;  // 1..3
    bool completed;
};

struct PriorityWeights {
    double urgency;
    double workload;
    double difficulty;
    double credit;
    std::string name;
};

inline PriorityWeights getPriorityProfile(const std::string& profile) {
    PriorityWeights w;
    if (profile == "deadline_rush") {
        w.urgency = 0.90; w.workload = 0.03; w.difficulty = 0.04; w.credit = 0.03; w.name = "deadline_rush";
    } else if (profile == "workload_balance") {
        w.urgency = 0.50; w.workload = 0.25; w.difficulty = 0.15; w.credit = 0.10; w.name = "workload_balance";
    } else if (profile == "exam_prep") {
        w.urgency = 0.45; w.workload = 0.15; w.difficulty = 0.25; w.credit = 0.15; w.name = "exam_prep";
    } else {
        // Default classic StudyPilot profile
        w.urgency = 0.85; w.workload = 0.05; w.difficulty = 0.05; w.credit = 0.05; w.name = "classic";
    }
    return w;
}

inline double scoreTaskWithProfile(const TaskMetricInput& t, const PriorityWeights& w) {
    double urgency = 0.0;
    if (t.daysLeft == -9999) urgency = 0.0;
    else if (t.daysLeft < 0) urgency = 100.0;
    else if (t.daysLeft == 0) urgency = 75.0;
    else urgency = 75.0 / (1.0 + static_cast<double>(t.daysLeft) / 3.0);

    double hrs = std::max(0.0, t.remainingHours);
    double workload = 100.0 * hrs / (hrs + 5.0);
    double diff = (std::max(1, std::min(3, t.difficulty)) - 1) * 50.0;
    double cred = (std::max(1, std::min(3, t.creditHours)) - 1) * 50.0;
    return urgency * w.urgency + workload * w.workload + diff * w.difficulty + cred * w.credit;
}

// Lightweight logistic overdue-risk predictor (0..100%)
// Uses deadline pressure, remaining hours, difficulty, and credit weight.
inline double predictOverdueRiskPct(const TaskMetricInput& t) {
    if (t.completed) return 0.0;
    if (t.daysLeft != -9999 && t.daysLeft < 0) return 100.0;
    double effDays = (t.daysLeft == -9999) ? 7.0 : std::max(0.25, static_cast<double>(t.daysLeft));
    double hrsPerDay = t.remainingHours / effDays;
    double z = -1.8 + 0.85 * hrsPerDay + 0.55 * (t.difficulty - 1) + 0.25 * (t.creditHours - 1);
    if (t.daysLeft == 0) z += 1.4;
    else if (t.daysLeft <= 2) z += 0.8;
    double p = 1.0 / (1.0 + std::exp(-z));
    return std::max(0.0, std::min(100.0, p * 100.0));
}

struct CourseLoadStat {
    std::string courseID;
    int totalTasks;
    int doneTasks;
    int pendingTasks;
    int overdueTasks;
    double hoursDone;
    double hoursRemaining;
};

struct AnalyticsReport {
    int totalTasks;
    int completedTasks;
    int pendingTasks;
    int overdueTasks;
    int dueIn3Days;
    double hoursDone;
    double hoursRemaining;
    double hoursInNext3Days;
    double completionRatePct;
    double healthScore; // 0..100
    bool workloadSpikeAlert;
    std::vector<CourseLoadStat> byCourse;
    std::vector<std::string> recommendations;
    std::vector<std::pair<int, double> > taskRisks; // (taskId, riskPct)
};

inline AnalyticsReport computeAnalytics(const std::vector<TaskMetricInput>& tasks) {
    AnalyticsReport r;
    r.totalTasks = static_cast<int>(tasks.size());
    r.completedTasks = 0; r.pendingTasks = 0; r.overdueTasks = 0; r.dueIn3Days = 0;
    r.hoursDone = 0.0; r.hoursRemaining = 0.0; r.hoursInNext3Days = 0.0;
    r.completionRatePct = 0.0; r.healthScore = 100.0; r.workloadSpikeAlert = false;

    std::map<std::string, CourseLoadStat> cmap;

    for (size_t i = 0; i < tasks.size(); ++i) {
        const TaskMetricInput& t = tasks[i];
        CourseLoadStat& cs = cmap[t.courseID];
        if (cs.courseID.empty()) {
            cs.courseID = t.courseID;
            cs.totalTasks = cs.doneTasks = cs.pendingTasks = cs.overdueTasks = 0;
            cs.hoursDone = cs.hoursRemaining = 0.0;
        }
        cs.totalTasks++;
        if (t.completed) {
            r.completedTasks++;
            r.hoursDone += t.estimatedHours;
            cs.doneTasks++;
            cs.hoursDone += t.estimatedHours;
        } else {
            r.pendingTasks++;
            double donePart = std::max(0.0, t.estimatedHours - t.remainingHours);
            r.hoursDone += donePart;
            r.hoursRemaining += t.remainingHours;
            cs.pendingTasks++;
            cs.hoursDone += donePart;
            cs.hoursRemaining += t.remainingHours;

            if (t.daysLeft != -9999 && t.daysLeft < 0) {
                r.overdueTasks++;
                cs.overdueTasks++;
            } else if (t.daysLeft != -9999 && t.daysLeft <= 3) {
                r.dueIn3Days++;
                r.hoursInNext3Days += t.remainingHours;
            }
            double risk = predictOverdueRiskPct(t);
            r.taskRisks.push_back(std::make_pair(t.id, risk));
            if (t.remainingHours >= 6.0 && t.daysLeft >= 0 && t.daysLeft <= 5) {
                r.recommendations.push_back("Split large task \"" + t.title + "\" (" + t.courseID + ") into 2-hour study blocks.");
            }
        }
    }

    for (std::map<std::string, CourseLoadStat>::const_iterator it = cmap.begin(); it != cmap.end(); ++it) {
        r.byCourse.push_back(it->second);
    }

    if (r.totalTasks > 0) {
        r.completionRatePct = 100.0 * static_cast<double>(r.completedTasks) / static_cast<double>(r.totalTasks);
    }
    r.workloadSpikeAlert = (r.hoursInNext3Days >= 10.0 || r.dueIn3Days >= 4);

    // Health score (0..100)
    double score = 100.0;
    score -= r.overdueTasks * 12.0;
    if (r.workloadSpikeAlert) score -= 10.0;
    score += (r.completionRatePct - 50.0) * 0.2;
    r.healthScore = std::max(0.0, std::min(100.0, score));

    if (r.overdueTasks > 0) {
        r.recommendations.push_back("You have overdue task(s): extend deadlines and reschedule them first.");
    }
    if (r.workloadSpikeAlert) {
        r.recommendations.push_back("Workload spike detected within the next 3 days: prioritize high-risk items early.");
    }
    if (r.pendingTasks == 0 && r.totalTasks > 0) {
        r.recommendations.push_back("All tasks are completed! Consider reviewing notes or preparing ahead.");
    }
    std::sort(r.taskRisks.begin(), r.taskRisks.end(), [](const std::pair<int, double>& a, const std::pair<int, double>& b) {
        return a.second > b.second;
    });
    return r;
}

} // namespace sp

#endif
