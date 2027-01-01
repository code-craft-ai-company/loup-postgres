expr {1+2}
%%%
expr {7/2}
%%%
expr {-7/2}
%%%
expr {-7%3}
%%%
expr {7%-3}
%%%
expr {2**10}
%%%
expr {2**100}
%%%
expr {2**-1}
%%%
expr {0**-1}
%%%
expr {(-1)**3}
%%%
expr {2.0**0.5}
%%%
expr {9223372036854775807+1}
%%%
expr {-9223372036854775808-1}
%%%
expr {9223372036854775807*9223372036854775807}
%%%
expr {123456789012345678901234567890/987654321}
%%%
expr {123456789012345678901234567890%987654321}
%%%
expr {-123456789012345678901234567890%987654321}
%%%
expr {1<<65}
%%%
expr {1<<-1}
%%%
expr {-1>>70}
%%%
expr {123456789012345678901234567890>>10}
%%%
expr {0xff & 0x0f}
%%%
expr {0b101|0o17}
%%%
expr {017}
%%%
expr {08}
%%%
expr {1_000}
%%%
expr {~5}
%%%
expr {~123456789012345678901234567890}
%%%
expr {!0}
%%%
expr {!"yes"}
%%%
expr {!"abc"}
%%%
expr {-"abc"}
%%%
expr {-"3"}
%%%
expr {+" 4 "}
%%%
expr {1/0}
%%%
expr {1%0}
%%%
expr {1.0/0}
%%%
expr {0.0/0.0}
%%%
expr {5.5%2}
%%%
expr {5%2.0}
%%%
expr {1e3}
%%%
expr {1e400}
%%%
expr {1.0}
%%%
expr {.5}
%%%
expr {5.}
%%%
expr {0.1+0.2}
%%%
expr {1/3.0}
%%%
expr {1e15}
%%%
expr {1e16}
%%%
expr {1e17}
%%%
expr {123456789.123456789}
%%%
expr {1e-5}
%%%
expr {0.0001}
%%%
expr {100000000000000000000.0}
%%%
expr {-0.0}
%%%
expr {1==1.0}
%%%
expr {"a"=="b"}
%%%
expr {"a"<"b"}
%%%
expr {"10"<"9"}
%%%
expr {10<9}
%%%
expr {"abc" eq "abc"}
%%%
expr {"abc" ne "abd"}
%%%
expr {1 eq 1.0}
%%%
expr {"a" in {a b c}}
%%%
expr {"d" in {a b c}}
%%%
expr {"d" ni {a b c}}
%%%
expr {1?2:3}
%%%
expr {0?2:3}
%%%
expr {1?2:[error x]}
%%%
expr {0&&[error x]}
%%%
expr {1||[error x]}
%%%
expr {"a"&&1}
%%%
expr {1&&"a"}
%%%
expr {"true"&&"off"}
%%%
expr {1&2.0}
%%%
expr {1^3}
%%%
expr {1.5&2}
%%%
expr {"" + 1}
%%%
expr {"a b" + 1}
%%%
expr {abs(-5)}
%%%
expr {abs(-5.5)}
%%%
expr {abs("x")}
%%%
expr {abs()}
%%%
expr {abs(1,2)}
%%%
expr {foo(1)}
%%%
expr {foo}
%%%
expr {sin(1)}
%%%
expr {cos(1)}
%%%
expr {tan(1)}
%%%
expr {asin(2)}
%%%
expr {acos(0.5)}
%%%
expr {atan(1)}
%%%
expr {atan2(1,2)}
%%%
expr {sinh(1)}
%%%
expr {cosh(1)}
%%%
expr {tanh(1)}
%%%
expr {exp(1)}
%%%
expr {exp(1000)}
%%%
expr {log(10)}
%%%
expr {log(0)}
%%%
expr {log(-1)}
%%%
expr {log10(1000)}
%%%
expr {sqrt(2)}
%%%
expr {sqrt(-1)}
%%%
expr {pow(2,10)}
%%%
expr {pow(0,-1)}
%%%
expr {pow(2,0.5)}
%%%
expr {hypot(3,4)}
%%%
expr {fmod(7,3)}
%%%
expr {fmod(7,0)}
%%%
expr {ceil(1.5)}
%%%
expr {floor(-1.5)}
%%%
expr {round(2.5)}
%%%
expr {round(-2.5)}
%%%
expr {round(1e20)}
%%%
expr {int(3.7)}
%%%
expr {int(1e10)}
%%%
expr {int(1e20)}
%%%
expr {wide(1e18)}
%%%
expr {wide(1e20)}
%%%
expr {entier(1e20)}
%%%
expr {double(5)}
%%%
expr {double("x")}
%%%
expr {bool(5)}
%%%
expr {bool("no")}
%%%
expr {isqrt(17)}
%%%
expr {isqrt(-1)}
%%%
expr {isqrt(123456789012345678901234567890)}
%%%
expr {max(1,2,3)}
%%%
expr {max()}
%%%
expr {max(1,2.5,"x")}
%%%
expr {min(3,1.5)}
%%%
expr {min("a")}
%%%
expr {1+}
%%%
expr {+}
%%%
expr {(1+2}
%%%
expr {1+2)}
%%%
expr {1 2}
%%%
expr {"abc}
%%%
expr "\{abc"
%%%
expr {$nosuch}
%%%
expr {$nosuch(1)}
%%%
expr {[nosuch]}
%%%
expr {1 = 2}
%%%
expr {1 === 2}
%%%
expr {1 <> 2}
%%%
expr {@}
%%%
expr {a+b}
%%%
expr {1+a}
%%%
expr {1,2}
%%%
expr {max(1,)}
%%%
expr {max(,1)}
%%%
expr {1 ? 2}
%%%
expr {1 : 2}
%%%
expr {1 ? 2 : 3 : 4}
%%%
expr {1?2:0?3:4}
%%%
expr {1+2*3-4/2%3}
%%%
expr {1<2<3}
%%%
expr {2**3**2}
%%%
expr {-2**2}
%%%
expr {!1+1}
%%%
expr {~1+1}
%%%
expr {1||0&&0}
%%%
expr {1|2^3&4}
%%%
expr {1<<2+1}
%%%
expr { 1  +  2 }
%%%
expr {[set x 5]*2}
%%%
expr {"[set x 5]"}
%%%
expr {"a$tcl_version"}
%%%
expr {{a$b}}
%%%
expr {{a b} eq "a b"}
%%%
expr {0x}
%%%
expr {0xg}
%%%
expr {0b2}
%%%
expr {0o8}
%%%
expr {1e}
%%%
expr {1e+}
%%%
expr {1.2.3}
%%%
expr {inf}
%%%
expr {-inf}
%%%
expr {nan}
%%%
expr {Inf+1}
%%%
expr {Inf-Inf}
%%%
expr {Inf==Inf}
%%%
expr {NaN==NaN}
%%%
expr {1.0e308*10}
%%%
expr {5 > 3 && 2 < 1}
%%%
expr {5 >= 5}
%%%
expr {5 <= 4}
%%%
expr {5 != 5}
%%%
expr {5.0 == 5}
%%%
expr {123456789012345678901234567890 == 123456789012345678901234567890.0}
%%%
expr {9007199254740993 == 9007199254740992.0}
%%%
expr {"0x10" == 16}
%%%
expr {" 1" == 1}
%%%
expr {"1 " eq 1}
%%%
expr {"" == 0}
%%%
expr {true}
%%%
expr {yes}
%%%
expr {off}
%%%
expr {true && false}
%%%
expr {true + 1}
%%%
expr {tru}
%%%
expr {1?yes:no}
%%%
expr {rand() < 1}
%%%
expr {srand(42)}
%%%
expr {srand(0)}
%%%
expr {srand("a")}
%%%
expr {1 in {1.0 2}}
%%%
expr {1.0 in {1.0 2}}
%%%
expr {(1)}
%%%
expr {()}
%%%
expr {((1)}
%%%
expr {"\x41"}
%%%
expr {"\u00e9"}
%%%
expr {{\x41}}
%%%
expr {"a\"b"}
%%%
expr 1+\
2
%%%
expr
%%%
expr 1 + 2
%%%
expr {1} + {2}
%%%
set a 5; expr {$a+1}
%%%
set a 5; expr $a+1
%%%
set a "1+2"; expr {$a}
%%%
set a "1+2"; expr $a
%%%
set a(x) 3; expr {$a(x)*2}
%%%
set a(x) 3; set i x; expr {$a($i)*2}
%%%
expr {${tcl_version}}
