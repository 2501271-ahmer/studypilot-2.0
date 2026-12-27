#ifndef STUDYPILOT_JSON_LITE_H
#define STUDYPILOT_JSON_LITE_H

#include <string>
#include <map>
#include <vector>
#include <cctype>
#include <cstdlib>
#include <sstream>

namespace sp {

// Strict recursive-descent JSON value/object parser (C++11, zero dependencies).
// Eliminates the substring-matching bugs of hand-rolled jget().
class JsonValue {
public:
    enum Type { Null, Bool, Number, String, Array, Object };

private:
    Type type_;
    bool boolVal_;
    double numVal_;
    std::string strVal_;
    std::vector<JsonValue> arrVal_;
    std::map<std::string, JsonValue> objVal_;

public:
    JsonValue() : type_(Null), boolVal_(false), numVal_(0.0) {}
    explicit JsonValue(bool b) : type_(Bool), boolVal_(b), numVal_(0.0) {}
    explicit JsonValue(double n) : type_(Number), boolVal_(false), numVal_(n) {}
    explicit JsonValue(const std::string& s) : type_(String), boolVal_(false), numVal_(0.0), strVal_(s) {}

    Type type() const { return type_; }
    bool isNull() const { return type_ == Null; }
    bool isObject() const { return type_ == Object; }
    bool isArray() const { return type_ == Array; }
    bool isString() const { return type_ == String; }
    bool isNumber() const { return type_ == Number; }
    bool isBool() const { return type_ == Bool; }

    static JsonValue makeObject() { JsonValue v; v.type_ = Object; return v; }
    static JsonValue makeArray() { JsonValue v; v.type_ = Array; return v; }

    void setField(const std::string& k, const JsonValue& v) { objVal_[k] = v; }
    void pushBack(const JsonValue& v) { arrVal_.push_back(v); }

    bool has(const std::string& k) const {
        return type_ == Object && objVal_.find(k) != objVal_.end();
    }

    const JsonValue* get(const std::string& k) const {
        if (type_ != Object) return nullptr;
        std::map<std::string, JsonValue>::const_iterator it = objVal_.find(k);
        return it == objVal_.end() ? nullptr : &it->second;
    }

    std::string asString(const std::string& def = "") const {
        if (type_ == String) return strVal_;
        if (type_ == Bool) return boolVal_ ? "true" : "false";
        if (type_ == Number) {
            std::ostringstream o; o << numVal_; return o.str();
        }
        return def;
    }

    double asNumber(double def = 0.0) const {
        if (type_ == Number) return numVal_;
        if (type_ == String) return std::atof(strVal_.c_str());
        if (type_ == Bool) return boolVal_ ? 1.0 : 0.0;
        return def;
    }

    int asInt(int def = 0) const {
        if (type_ == Number) return static_cast<int>(numVal_);
        if (type_ == String) return std::atoi(strVal_.c_str());
        if (type_ == Bool) return boolVal_ ? 1 : 0;
        return def;
    }

    bool asBool(bool def = false) const {
        if (type_ == Bool) return boolVal_;
        if (type_ == Number) return numVal_ != 0.0;
        if (type_ == String) return strVal_ == "true" || strVal_ == "1";
        return def;
    }

    std::string getString(const std::string& k, const std::string& def = "") const {
        const JsonValue* p = get(k);
        return p ? p->asString(def) : def;
    }
    double getNumber(const std::string& k, double def = 0.0) const {
        const JsonValue* p = get(k);
        return p ? p->asNumber(def) : def;
    }
    int getInt(const std::string& k, int def = 0) const {
        const JsonValue* p = get(k);
        return p ? p->asInt(def) : def;
    }
    bool getBool(const std::string& k, bool def = false) const {
        const JsonValue* p = get(k);
        return p ? p->asBool(def) : def;
    }
    const std::vector<JsonValue>& asArray() const { return arrVal_; }
};

class JsonParser {
    const std::string& s_;
    size_t i_;

    void skipWs() {
        while (i_ < s_.size() && std::isspace(static_cast<unsigned char>(s_[i_]))) ++i_;
    }

    bool parseString(std::string& out) {
        if (i_ >= s_.size() || s_[i_] != '"') return false;
        ++i_;
        out.clear();
        while (i_ < s_.size()) {
            char c = s_[i_++];
            if (c == '"') return true;
            if (c == '\\') {
                if (i_ >= s_.size()) return false;
                char e = s_[i_++];
                if (e == '"') out.push_back('"');
                else if (e == '\\') out.push_back('\\');
                else if (e == '/') out.push_back('/');
                else if (e == 'b') out.push_back('\b');
                else if (e == 'f') out.push_back('\f');
                else if (e == 'n') out.push_back('\n');
                else if (e == 'r') out.push_back('\r');
                else if (e == 't') out.push_back('\t');
                else if (e == 'u' && i_ + 4 <= s_.size()) {
                    int code = 0;
                    std::istringstream iss(s_.substr(i_, 4));
                    iss >> std::hex >> code;
                    i_ += 4;
                    out.push_back(code < 128 ? static_cast<char>(code) : '?');
                } else {
                    out.push_back(e);
                }
            } else {
                out.push_back(c);
            }
        }
        return false;
    }

    bool parseValue(JsonValue& out, int depth) {
        if (depth > 32) return false;
        skipWs();
        if (i_ >= s_.size()) return false;
        char c = s_[i_];
        if (c == '{') {
            ++i_;
            out = JsonValue::makeObject();
            skipWs();
            if (i_ < s_.size() && s_[i_] == '}') { ++i_; return true; }
            while (i_ < s_.size()) {
                skipWs();
                std::string key;
                if (!parseString(key)) return false;
                skipWs();
                if (i_ >= s_.size() || s_[i_] != ':') return false;
                ++i_;
                JsonValue val;
                if (!parseValue(val, depth + 1)) return false;
                out.setField(key, val);
                skipWs();
                if (i_ >= s_.size()) return false;
                if (s_[i_] == '}') { ++i_; return true; }
                if (s_[i_] != ',') return false;
                ++i_;
            }
            return false;
        }
        if (c == '[') {
            ++i_;
            out = JsonValue::makeArray();
            skipWs();
            if (i_ < s_.size() && s_[i_] == ']') { ++i_; return true; }
            while (i_ < s_.size()) {
                JsonValue elem;
                if (!parseValue(elem, depth + 1)) return false;
                out.pushBack(elem);
                skipWs();
                if (i_ >= s_.size()) return false;
                if (s_[i_] == ']') { ++i_; return true; }
                if (s_[i_] != ',') return false;
                ++i_;
            }
            return false;
        }
        if (c == '"') {
            std::string str;
            if (!parseString(str)) return false;
            out = JsonValue(str);
            return true;
        }
        if (s_.compare(i_, 4, "true") == 0) { i_ += 4; out = JsonValue(true); return true; }
        if (s_.compare(i_, 5, "false") == 0) { i_ += 5; out = JsonValue(false); return true; }
        if (s_.compare(i_, 4, "null") == 0) { i_ += 4; out = JsonValue(); return true; }
        if (c == '-' || std::isdigit(static_cast<unsigned char>(c))) {
            size_t start = i_;
            if (s_[i_] == '-') ++i_;
            while (i_ < s_.size() && std::isdigit(static_cast<unsigned char>(s_[i_]))) ++i_;
            if (i_ < s_.size() && s_[i_] == '.') {
                ++i_;
                while (i_ < s_.size() && std::isdigit(static_cast<unsigned char>(s_[i_]))) ++i_;
            }
            if (i_ < s_.size() && (s_[i_] == 'e' || s_[i_] == 'E')) {
                ++i_;
                if (i_ < s_.size() && (s_[i_] == '+' || s_[i_] == '-')) ++i_;
                while (i_ < s_.size() && std::isdigit(static_cast<unsigned char>(s_[i_]))) ++i_;
            }
            out = JsonValue(std::atof(s_.substr(start, i_ - start).c_str()));
            return true;
        }
        return false;
    }

public:
    explicit JsonParser(const std::string& input) : s_(input), i_(0) {}
    bool parse(JsonValue& out) { return parseValue(out, 0); }
};

inline bool parseJson(const std::string& input, JsonValue& out) {
    JsonParser p(input);
    return p.parse(out);
}

} // namespace sp

#endif
