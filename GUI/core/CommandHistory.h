#ifndef STUDYPILOT_COMMAND_HISTORY_H
#define STUDYPILOT_COMMAND_HISTORY_H

#include <string>
#include <vector>
#include <cstddef>

namespace sp {

// Bounded Undo/Redo Command Stack (generalizes single-purpose UndoStack).
struct CommandEntry {
    std::string action;   // "delete_task", "edit_task", "complete_task", "deadline_task"
    int targetId;
    std::string summary;
    std::string payload;  // serialized snapshot before action
};

class CommandHistory {
    std::vector<CommandEntry> undo_;
    std::vector<CommandEntry> redo_;
    size_t maxDepth_;

public:
    explicit CommandHistory(size_t maxDepth = 50) : maxDepth_(maxDepth < 1 ? 1 : maxDepth) {}

    void push(const CommandEntry& e) {
        if (undo_.size() >= maxDepth_) {
            undo_.erase(undo_.begin());
        }
        undo_.push_back(e);
        redo_.clear();
    }

    bool canUndo() const { return !undo_.empty(); }
    bool canRedo() const { return !redo_.empty(); }
    size_t undoCount() const { return undo_.size(); }
    size_t redoCount() const { return redo_.size(); }

    bool popUndo(CommandEntry& out) {
        if (undo_.empty()) return false;
        out = undo_.back();
        undo_.pop_back();
        redo_.push_back(out);
        return true;
    }

    bool popRedo(CommandEntry& out) {
        if (redo_.empty()) return false;
        out = redo_.back();
        redo_.pop_back();
        undo_.push_back(out);
        return true;
    }

    const std::vector<CommandEntry>& undoItems() const { return undo_; }
    void clear() { undo_.clear(); redo_.clear(); }
};

} // namespace sp

#endif
