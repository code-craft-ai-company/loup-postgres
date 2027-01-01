clock
%%%
clock foo
%%%
clock format
%%%
clock format x
%%%
clock format 0 -foo 1
%%%
clock format 0 -gmt
%%%
clock format 0 -gmt x
%%%
clock format 0 -gmt 1 -timezone :UTC
%%%
clock add
%%%
clock add 0 1
%%%
clock add 0 1 blah
%%%
clock add x 1 day
%%%
clock add 0 x day
%%%
clock add 0 1 day -foo 1
%%%
clock seconds 1
%%%
clock clicks -foo
%%%
clock clicks a b
%%%
clock microseconds 2
%%%
clock milliseconds 2
%%%
clock scan
%%%
clock scan blah
%%%
clock scan {2020-13-45}
%%%
clock format 0 -gmt 1
%%%
clock format 0 -gmt 1 -format {%a|%A|%b|%B|%c|%C|%d|%D|%e|%g|%G|%h|%H|%I|%j|%J|%k|%l|%m|%M|%N|%p|%P|%r|%R|%S|%s|%T|%u|%U|%V|%w|%W|%x|%X|%y|%Y|%z|%Z|%%|%+|%EE|%EC|%Ey|%EY|%Ex|%EX|%Ec|%Eq|%Od|%OH|%OI|%Om|%OM|%OS|%Ou|%Ow|%Oy|%Oq|%Q|%q}
%%%
clock format 1 -gmt 1
%%%
clock format 1 -gmt 1 -format {%a|%A|%b|%B|%c|%C|%d|%D|%e|%g|%G|%h|%H|%I|%j|%J|%k|%l|%m|%M|%N|%p|%P|%r|%R|%S|%s|%T|%u|%U|%V|%w|%W|%x|%X|%y|%Y|%z|%Z|%%|%+|%EE|%EC|%Ey|%EY|%Ex|%EX|%Ec|%Eq|%Od|%OH|%OI|%Om|%OM|%OS|%Ou|%Ow|%Oy|%Oq|%Q|%q}
%%%
clock format -1 -gmt 1
%%%
clock format -1 -gmt 1 -format {%a|%A|%b|%B|%c|%C|%d|%D|%e|%g|%G|%h|%H|%I|%j|%J|%k|%l|%m|%M|%N|%p|%P|%r|%R|%S|%s|%T|%u|%U|%V|%w|%W|%x|%X|%y|%Y|%z|%Z|%%|%+|%EE|%EC|%Ey|%EY|%Ex|%EX|%Ec|%Eq|%Od|%OH|%OI|%Om|%OM|%OS|%Ou|%Ow|%Oy|%Oq|%Q|%q}
%%%
clock format 1700000000 -gmt 1
%%%
clock format 1700000000 -gmt 1 -format {%a|%A|%b|%B|%c|%C|%d|%D|%e|%g|%G|%h|%H|%I|%j|%J|%k|%l|%m|%M|%N|%p|%P|%r|%R|%S|%s|%T|%u|%U|%V|%w|%W|%x|%X|%y|%Y|%z|%Z|%%|%+|%EE|%EC|%Ey|%EY|%Ex|%EX|%Ec|%Eq|%Od|%OH|%OI|%Om|%OM|%OS|%Ou|%Ow|%Oy|%Oq|%Q|%q}
%%%
clock format 1709210096 -gmt 1
%%%
clock format 1709210096 -gmt 1 -format {%a|%A|%b|%B|%c|%C|%d|%D|%e|%g|%G|%h|%H|%I|%j|%J|%k|%l|%m|%M|%N|%p|%P|%r|%R|%S|%s|%T|%u|%U|%V|%w|%W|%x|%X|%y|%Y|%z|%Z|%%|%+|%EE|%EC|%Ey|%EY|%Ex|%EX|%Ec|%Eq|%Od|%OH|%OI|%Om|%OM|%OS|%Ou|%Ow|%Oy|%Oq|%Q|%q}
%%%
clock format 951782400 -gmt 1
%%%
clock format 951782400 -gmt 1 -format {%a|%A|%b|%B|%c|%C|%d|%D|%e|%g|%G|%h|%H|%I|%j|%J|%k|%l|%m|%M|%N|%p|%P|%r|%R|%S|%s|%T|%u|%U|%V|%w|%W|%x|%X|%y|%Y|%z|%Z|%%|%+|%EE|%EC|%Ey|%EY|%Ex|%EX|%Ec|%Eq|%Od|%OH|%OI|%Om|%OM|%OS|%Ou|%Ow|%Oy|%Oq|%Q|%q}
%%%
clock format -2208988800 -gmt 1
%%%
clock format -2208988800 -gmt 1 -format {%a|%A|%b|%B|%c|%C|%d|%D|%e|%g|%G|%h|%H|%I|%j|%J|%k|%l|%m|%M|%N|%p|%P|%r|%R|%S|%s|%T|%u|%U|%V|%w|%W|%x|%X|%y|%Y|%z|%Z|%%|%+|%EE|%EC|%Ey|%EY|%Ex|%EX|%Ec|%Eq|%Od|%OH|%OI|%Om|%OM|%OS|%Ou|%Ow|%Oy|%Oq|%Q|%q}
%%%
clock format 4102444799 -gmt 1
%%%
clock format 4102444799 -gmt 1 -format {%a|%A|%b|%B|%c|%C|%d|%D|%e|%g|%G|%h|%H|%I|%j|%J|%k|%l|%m|%M|%N|%p|%P|%r|%R|%S|%s|%T|%u|%U|%V|%w|%W|%x|%X|%y|%Y|%z|%Z|%%|%+|%EE|%EC|%Ey|%EY|%Ex|%EX|%Ec|%Eq|%Od|%OH|%OI|%Om|%OM|%OS|%Ou|%Ow|%Oy|%Oq|%Q|%q}
%%%
clock format 1704067199 -gmt 1
%%%
clock format 1704067199 -gmt 1 -format {%a|%A|%b|%B|%c|%C|%d|%D|%e|%g|%G|%h|%H|%I|%j|%J|%k|%l|%m|%M|%N|%p|%P|%r|%R|%S|%s|%T|%u|%U|%V|%w|%W|%x|%X|%y|%Y|%z|%Z|%%|%+|%EE|%EC|%Ey|%EY|%Ex|%EX|%Ec|%Eq|%Od|%OH|%OI|%Om|%OM|%OS|%Ou|%Ow|%Oy|%Oq|%Q|%q}
%%%
clock format 1704067200 -gmt 1
%%%
clock format 1704067200 -gmt 1 -format {%a|%A|%b|%B|%c|%C|%d|%D|%e|%g|%G|%h|%H|%I|%j|%J|%k|%l|%m|%M|%N|%p|%P|%r|%R|%S|%s|%T|%u|%U|%V|%w|%W|%x|%X|%y|%Y|%z|%Z|%%|%+|%EE|%EC|%Ey|%EY|%Ex|%EX|%Ec|%Eq|%Od|%OH|%OI|%Om|%OM|%OS|%Ou|%Ow|%Oy|%Oq|%Q|%q}
%%%
clock format 1609459200 -gmt 1
%%%
clock format 1609459200 -gmt 1 -format {%a|%A|%b|%B|%c|%C|%d|%D|%e|%g|%G|%h|%H|%I|%j|%J|%k|%l|%m|%M|%N|%p|%P|%r|%R|%S|%s|%T|%u|%U|%V|%w|%W|%x|%X|%y|%Y|%z|%Z|%%|%+|%EE|%EC|%Ey|%EY|%Ex|%EX|%Ec|%Eq|%Od|%OH|%OI|%Om|%OM|%OS|%Ou|%Ow|%Oy|%Oq|%Q|%q}
%%%
clock format -62135596800 -gmt 1
%%%
clock format -62135596800 -gmt 1 -format {%a|%A|%b|%B|%c|%C|%d|%D|%e|%g|%G|%h|%H|%I|%j|%J|%k|%l|%m|%M|%N|%p|%P|%r|%R|%S|%s|%T|%u|%U|%V|%w|%W|%x|%X|%y|%Y|%z|%Z|%%|%+|%EE|%EC|%Ey|%EY|%Ex|%EX|%Ec|%Eq|%Od|%OH|%OI|%Om|%OM|%OS|%Ou|%Ow|%Oy|%Oq|%Q|%q}
%%%
clock format -62135596801 -gmt 1
%%%
clock format -62135596801 -gmt 1 -format {%a|%A|%b|%B|%c|%C|%d|%D|%e|%g|%G|%h|%H|%I|%j|%J|%k|%l|%m|%M|%N|%p|%P|%r|%R|%S|%s|%T|%u|%U|%V|%w|%W|%x|%X|%y|%Y|%z|%Z|%%|%+|%EE|%EC|%Ey|%EY|%Ex|%EX|%Ec|%Eq|%Od|%OH|%OI|%Om|%OM|%OS|%Ou|%Ow|%Oy|%Oq|%Q|%q}
%%%
clock format -99999999999 -gmt 1
%%%
clock format -99999999999 -gmt 1 -format {%a|%A|%b|%B|%c|%C|%d|%D|%e|%g|%G|%h|%H|%I|%j|%J|%k|%l|%m|%M|%N|%p|%P|%r|%R|%S|%s|%T|%u|%U|%V|%w|%W|%x|%X|%y|%Y|%z|%Z|%%|%+|%EE|%EC|%Ey|%EY|%Ex|%EX|%Ec|%Eq|%Od|%OH|%OI|%Om|%OM|%OS|%Ou|%Ow|%Oy|%Oq|%Q|%q}
%%%
clock format 253402300800 -gmt 1
%%%
clock format 253402300800 -gmt 1 -format {%a|%A|%b|%B|%c|%C|%d|%D|%e|%g|%G|%h|%H|%I|%j|%J|%k|%l|%m|%M|%N|%p|%P|%r|%R|%S|%s|%T|%u|%U|%V|%w|%W|%x|%X|%y|%Y|%z|%Z|%%|%+|%EE|%EC|%Ey|%EY|%Ex|%EX|%Ec|%Eq|%Od|%OH|%OI|%Om|%OM|%OS|%Ou|%Ow|%Oy|%Oq|%Q|%q}
%%%
clock format 1230767999 -gmt 1
%%%
clock format 1230767999 -gmt 1 -format {%a|%A|%b|%B|%c|%C|%d|%D|%e|%g|%G|%h|%H|%I|%j|%J|%k|%l|%m|%M|%N|%p|%P|%r|%R|%S|%s|%T|%u|%U|%V|%w|%W|%x|%X|%y|%Y|%z|%Z|%%|%+|%EE|%EC|%Ey|%EY|%Ex|%EX|%Ec|%Eq|%Od|%OH|%OI|%Om|%OM|%OS|%Ou|%Ow|%Oy|%Oq|%Q|%q}
%%%
clock format -12219292800 -gmt 1
%%%
clock format -12219292800 -gmt 1 -format {%a|%A|%b|%B|%c|%C|%d|%D|%e|%g|%G|%h|%H|%I|%j|%J|%k|%l|%m|%M|%N|%p|%P|%r|%R|%S|%s|%T|%u|%U|%V|%w|%W|%x|%X|%y|%Y|%z|%Z|%%|%+|%EE|%EC|%Ey|%EY|%Ex|%EX|%Ec|%Eq|%Od|%OH|%OI|%Om|%OM|%OS|%Ou|%Ow|%Oy|%Oq|%Q|%q}
%%%
clock format -12219292801 -gmt 1
%%%
clock format -12219292801 -gmt 1 -format {%a|%A|%b|%B|%c|%C|%d|%D|%e|%g|%G|%h|%H|%I|%j|%J|%k|%l|%m|%M|%N|%p|%P|%r|%R|%S|%s|%T|%u|%U|%V|%w|%W|%x|%X|%y|%Y|%z|%Z|%%|%+|%EE|%EC|%Ey|%EY|%Ex|%EX|%Ec|%Eq|%Od|%OH|%OI|%Om|%OM|%OS|%Ou|%Ow|%Oy|%Oq|%Q|%q}
%%%
clock format -6857222400 -gmt 1
%%%
clock format -6857222400 -gmt 1 -format {%a|%A|%b|%B|%c|%C|%d|%D|%e|%g|%G|%h|%H|%I|%j|%J|%k|%l|%m|%M|%N|%p|%P|%r|%R|%S|%s|%T|%u|%U|%V|%w|%W|%x|%X|%y|%Y|%z|%Z|%%|%+|%EE|%EC|%Ey|%EY|%Ex|%EX|%Ec|%Eq|%Od|%OH|%OI|%Om|%OM|%OS|%Ou|%Ow|%Oy|%Oq|%Q|%q}
%%%
clock format 999999999999 -gmt 1
%%%
clock format 999999999999 -gmt 1 -format {%a|%A|%b|%B|%c|%C|%d|%D|%e|%g|%G|%h|%H|%I|%j|%J|%k|%l|%m|%M|%N|%p|%P|%r|%R|%S|%s|%T|%u|%U|%V|%w|%W|%x|%X|%y|%Y|%z|%Z|%%|%+|%EE|%EC|%Ey|%EY|%Ex|%EX|%Ec|%Eq|%Od|%OH|%OI|%Om|%OM|%OS|%Ou|%Ow|%Oy|%Oq|%Q|%q}
%%%
clock format 0 -timezone :America/New_York -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1700000000 -timezone :America/New_York -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1720000000 -timezone :America/New_York -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1711846800 -timezone :America/New_York -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1711846799 -timezone :America/New_York -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1710054000 -timezone :America/New_York -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1710053999 -timezone :America/New_York -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1730610000 -timezone :America/New_York -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format -1000000000 -timezone :America/New_York -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock scan {2024-07-01 12:00:00} -timezone :America/New_York
%%%
clock add 1710000000 1 month 3 days 5 hours -timezone :America/New_York
%%%
clock format 0 -timezone :Europe/Berlin -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1700000000 -timezone :Europe/Berlin -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1720000000 -timezone :Europe/Berlin -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1711846800 -timezone :Europe/Berlin -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1711846799 -timezone :Europe/Berlin -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1710054000 -timezone :Europe/Berlin -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1710053999 -timezone :Europe/Berlin -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1730610000 -timezone :Europe/Berlin -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format -1000000000 -timezone :Europe/Berlin -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock scan {2024-07-01 12:00:00} -timezone :Europe/Berlin
%%%
clock add 1710000000 1 month 3 days 5 hours -timezone :Europe/Berlin
%%%
clock format 0 -timezone :Asia/Kolkata -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1700000000 -timezone :Asia/Kolkata -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1720000000 -timezone :Asia/Kolkata -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1711846800 -timezone :Asia/Kolkata -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1711846799 -timezone :Asia/Kolkata -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1710054000 -timezone :Asia/Kolkata -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1710053999 -timezone :Asia/Kolkata -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1730610000 -timezone :Asia/Kolkata -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format -1000000000 -timezone :Asia/Kolkata -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock scan {2024-07-01 12:00:00} -timezone :Asia/Kolkata
%%%
clock add 1710000000 1 month 3 days 5 hours -timezone :Asia/Kolkata
%%%
clock format 0 -timezone EST5EDT -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1700000000 -timezone EST5EDT -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1720000000 -timezone EST5EDT -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1711846800 -timezone EST5EDT -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1711846799 -timezone EST5EDT -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1710054000 -timezone EST5EDT -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1710053999 -timezone EST5EDT -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1730610000 -timezone EST5EDT -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format -1000000000 -timezone EST5EDT -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock scan {2024-07-01 12:00:00} -timezone EST5EDT
%%%
clock add 1710000000 1 month 3 days 5 hours -timezone EST5EDT
%%%
clock format 0 -timezone CET-1CEST -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1700000000 -timezone CET-1CEST -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1720000000 -timezone CET-1CEST -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1711846800 -timezone CET-1CEST -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1711846799 -timezone CET-1CEST -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1710054000 -timezone CET-1CEST -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1710053999 -timezone CET-1CEST -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1730610000 -timezone CET-1CEST -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format -1000000000 -timezone CET-1CEST -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock scan {2024-07-01 12:00:00} -timezone CET-1CEST
%%%
clock add 1710000000 1 month 3 days 5 hours -timezone CET-1CEST
%%%
clock format 0 -timezone UTC -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1700000000 -timezone UTC -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1720000000 -timezone UTC -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1711846800 -timezone UTC -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1711846799 -timezone UTC -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1710054000 -timezone UTC -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1710053999 -timezone UTC -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1730610000 -timezone UTC -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format -1000000000 -timezone UTC -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock scan {2024-07-01 12:00:00} -timezone UTC
%%%
clock add 1710000000 1 month 3 days 5 hours -timezone UTC
%%%
clock format 0 -timezone :UTC -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1700000000 -timezone :UTC -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1720000000 -timezone :UTC -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1711846800 -timezone :UTC -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1711846799 -timezone :UTC -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1710054000 -timezone :UTC -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1710053999 -timezone :UTC -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1730610000 -timezone :UTC -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format -1000000000 -timezone :UTC -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock scan {2024-07-01 12:00:00} -timezone :UTC
%%%
clock add 1710000000 1 month 3 days 5 hours -timezone :UTC
%%%
clock format 0 -timezone GMT0 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1700000000 -timezone GMT0 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1720000000 -timezone GMT0 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1711846800 -timezone GMT0 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1711846799 -timezone GMT0 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1710054000 -timezone GMT0 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1710053999 -timezone GMT0 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1730610000 -timezone GMT0 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format -1000000000 -timezone GMT0 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock scan {2024-07-01 12:00:00} -timezone GMT0
%%%
clock add 1710000000 1 month 3 days 5 hours -timezone GMT0
%%%
clock format 0 -timezone Europe/London -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1700000000 -timezone Europe/London -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1720000000 -timezone Europe/London -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1711846800 -timezone Europe/London -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1711846799 -timezone Europe/London -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1710054000 -timezone Europe/London -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1710053999 -timezone Europe/London -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1730610000 -timezone Europe/London -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format -1000000000 -timezone Europe/London -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock scan {2024-07-01 12:00:00} -timezone Europe/London
%%%
clock add 1710000000 1 month 3 days 5 hours -timezone Europe/London
%%%
clock format 0 -timezone +0530 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1700000000 -timezone +0530 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1720000000 -timezone +0530 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1711846800 -timezone +0530 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1711846799 -timezone +0530 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1710054000 -timezone +0530 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1710053999 -timezone +0530 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1730610000 -timezone +0530 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format -1000000000 -timezone +0530 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock scan {2024-07-01 12:00:00} -timezone +0530
%%%
clock add 1710000000 1 month 3 days 5 hours -timezone +0530
%%%
clock format 0 -timezone -03:30 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1700000000 -timezone -03:30 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1720000000 -timezone -03:30 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1711846800 -timezone -03:30 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1711846799 -timezone -03:30 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1710054000 -timezone -03:30 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1710053999 -timezone -03:30 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1730610000 -timezone -03:30 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format -1000000000 -timezone -03:30 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock scan {2024-07-01 12:00:00} -timezone -03:30
%%%
clock add 1710000000 1 month 3 days 5 hours -timezone -03:30
%%%
clock format 0 -timezone +01:02:03 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1700000000 -timezone +01:02:03 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1720000000 -timezone +01:02:03 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1711846800 -timezone +01:02:03 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1711846799 -timezone +01:02:03 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1710054000 -timezone +01:02:03 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1710053999 -timezone +01:02:03 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1730610000 -timezone +01:02:03 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format -1000000000 -timezone +01:02:03 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock scan {2024-07-01 12:00:00} -timezone +01:02:03
%%%
clock add 1710000000 1 month 3 days 5 hours -timezone +01:02:03
%%%
clock format 0 -timezone NZST-12NZDT,M9.5.0,M4.1.0/3 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1700000000 -timezone NZST-12NZDT,M9.5.0,M4.1.0/3 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1720000000 -timezone NZST-12NZDT,M9.5.0,M4.1.0/3 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1711846800 -timezone NZST-12NZDT,M9.5.0,M4.1.0/3 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1711846799 -timezone NZST-12NZDT,M9.5.0,M4.1.0/3 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1710054000 -timezone NZST-12NZDT,M9.5.0,M4.1.0/3 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1710053999 -timezone NZST-12NZDT,M9.5.0,M4.1.0/3 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1730610000 -timezone NZST-12NZDT,M9.5.0,M4.1.0/3 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format -1000000000 -timezone NZST-12NZDT,M9.5.0,M4.1.0/3 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock scan {2024-07-01 12:00:00} -timezone NZST-12NZDT,M9.5.0,M4.1.0/3
%%%
clock add 1710000000 1 month 3 days 5 hours -timezone NZST-12NZDT,M9.5.0,M4.1.0/3
%%%
clock format 0 -timezone <X+3>-3 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1700000000 -timezone <X+3>-3 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1720000000 -timezone <X+3>-3 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1711846800 -timezone <X+3>-3 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1711846799 -timezone <X+3>-3 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1710054000 -timezone <X+3>-3 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1710053999 -timezone <X+3>-3 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1730610000 -timezone <X+3>-3 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format -1000000000 -timezone <X+3>-3 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock scan {2024-07-01 12:00:00} -timezone <X+3>-3
%%%
clock add 1710000000 1 month 3 days 5 hours -timezone <X+3>-3
%%%
clock format 0 -timezone AAA4 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1700000000 -timezone AAA4 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1720000000 -timezone AAA4 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1711846800 -timezone AAA4 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1711846799 -timezone AAA4 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1710054000 -timezone AAA4 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1710053999 -timezone AAA4 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1730610000 -timezone AAA4 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format -1000000000 -timezone AAA4 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock scan {2024-07-01 12:00:00} -timezone AAA4
%%%
clock add 1710000000 1 month 3 days 5 hours -timezone AAA4
%%%
clock format 0 -timezone foo -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1700000000 -timezone foo -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1720000000 -timezone foo -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1711846800 -timezone foo -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1711846799 -timezone foo -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1710054000 -timezone foo -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1710053999 -timezone foo -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1730610000 -timezone foo -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format -1000000000 -timezone foo -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock scan {2024-07-01 12:00:00} -timezone foo
%%%
clock add 1710000000 1 month 3 days 5 hours -timezone foo
%%%
clock format 0 -timezone Foo/Bar -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1700000000 -timezone Foo/Bar -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1720000000 -timezone Foo/Bar -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1711846800 -timezone Foo/Bar -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1711846799 -timezone Foo/Bar -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1710054000 -timezone Foo/Bar -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1710053999 -timezone Foo/Bar -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1730610000 -timezone Foo/Bar -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format -1000000000 -timezone Foo/Bar -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock scan {2024-07-01 12:00:00} -timezone Foo/Bar
%%%
clock add 1710000000 1 month 3 days 5 hours -timezone Foo/Bar
%%%
clock format 0 -timezone CST6CDT -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1700000000 -timezone CST6CDT -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1720000000 -timezone CST6CDT -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1711846800 -timezone CST6CDT -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1711846799 -timezone CST6CDT -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1710054000 -timezone CST6CDT -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1710053999 -timezone CST6CDT -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1730610000 -timezone CST6CDT -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format -1000000000 -timezone CST6CDT -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock scan {2024-07-01 12:00:00} -timezone CST6CDT
%%%
clock add 1710000000 1 month 3 days 5 hours -timezone CST6CDT
%%%
clock format 0 -timezone EET-2EEST -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1700000000 -timezone EET-2EEST -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1720000000 -timezone EET-2EEST -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1711846800 -timezone EET-2EEST -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1711846799 -timezone EET-2EEST -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1710054000 -timezone EET-2EEST -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1710053999 -timezone EET-2EEST -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1730610000 -timezone EET-2EEST -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format -1000000000 -timezone EET-2EEST -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock scan {2024-07-01 12:00:00} -timezone EET-2EEST
%%%
clock add 1710000000 1 month 3 days 5 hours -timezone EET-2EEST
%%%
clock format 0 -timezone AEST-10AEDT,M10.1.0,M4.1.0/3 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1700000000 -timezone AEST-10AEDT,M10.1.0,M4.1.0/3 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1720000000 -timezone AEST-10AEDT,M10.1.0,M4.1.0/3 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1711846800 -timezone AEST-10AEDT,M10.1.0,M4.1.0/3 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1711846799 -timezone AEST-10AEDT,M10.1.0,M4.1.0/3 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1710054000 -timezone AEST-10AEDT,M10.1.0,M4.1.0/3 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1710053999 -timezone AEST-10AEDT,M10.1.0,M4.1.0/3 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format 1730610000 -timezone AEST-10AEDT,M10.1.0,M4.1.0/3 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock format -1000000000 -timezone AEST-10AEDT,M10.1.0,M4.1.0/3 -format {%Y-%m-%d %H:%M:%S %z %Z}
%%%
clock scan {2024-07-01 12:00:00} -timezone AEST-10AEDT,M10.1.0,M4.1.0/3
%%%
clock add 1710000000 1 month 3 days 5 hours -timezone AEST-10AEDT,M10.1.0,M4.1.0/3
%%%
clock scan {2024-02-29} -base 1710000000 -gmt 1
%%%
clock scan {Feb 29, 2024} -base 1710000000 -gmt 1
%%%
clock scan {29 Feb 2024} -base 1710000000 -gmt 1
%%%
clock scan {29-Feb-2024} -base 1710000000 -gmt 1
%%%
clock scan {2/29/2024} -base 1710000000 -gmt 1
%%%
clock scan {2/29/24} -base 1710000000 -gmt 1
%%%
clock scan {2/29} -base 1710000000 -gmt 1
%%%
clock scan {12:30} -base 1710000000 -gmt 1
%%%
clock scan {12:30:45} -base 1710000000 -gmt 1
%%%
clock scan {12:30 pm} -base 1710000000 -gmt 1
%%%
clock scan {12:30 am} -base 1710000000 -gmt 1
%%%
clock scan {12 am} -base 1710000000 -gmt 1
%%%
clock scan {12 pm} -base 1710000000 -gmt 1
%%%
clock scan {13 pm} -base 1710000000 -gmt 1
%%%
clock scan {0 am} -base 1710000000 -gmt 1
%%%
clock scan {3pm} -base 1710000000 -gmt 1
%%%
clock scan {3 p.m.} -base 1710000000 -gmt 1
%%%
clock scan {12:60} -base 1710000000 -gmt 1
%%%
clock scan {25:00} -base 1710000000 -gmt 1
%%%
clock scan {noon} -base 1710000000 -gmt 1
%%%
clock scan {today} -base 1710000000 -gmt 1
%%%
clock scan {tomorrow} -base 1710000000 -gmt 1
%%%
clock scan {yesterday} -base 1710000000 -gmt 1
%%%
clock scan {now} -base 1710000000 -gmt 1
%%%
clock scan {next week} -base 1710000000 -gmt 1
%%%
clock scan {next month} -base 1710000000 -gmt 1
%%%
clock scan {next year} -base 1710000000 -gmt 1
%%%
clock scan {last week} -base 1710000000 -gmt 1
%%%
clock scan {last month} -base 1710000000 -gmt 1
%%%
clock scan {3 days ago} -base 1710000000 -gmt 1
%%%
clock scan {3 days} -base 1710000000 -gmt 1
%%%
clock scan {-3 days} -base 1710000000 -gmt 1
%%%
clock scan {+ 2 weeks} -base 1710000000 -gmt 1
%%%
clock scan {1 fortnight} -base 1710000000 -gmt 1
%%%
clock scan {2 fortnights ago} -base 1710000000 -gmt 1
%%%
clock scan {1 year 2 months} -base 1710000000 -gmt 1
%%%
clock scan {next monday} -base 1710000000 -gmt 1
%%%
clock scan {monday} -base 1710000000 -gmt 1
%%%
clock scan {Mon} -base 1710000000 -gmt 1
%%%
clock scan {Tues} -base 1710000000 -gmt 1
%%%
clock scan {Wednes} -base 1710000000 -gmt 1
%%%
clock scan {thurs} -base 1710000000 -gmt 1
%%%
clock scan {friday,} -base 1710000000 -gmt 1
%%%
clock scan {last friday} -base 1710000000 -gmt 1
%%%
clock scan {3 friday} -base 1710000000 -gmt 1
%%%
clock scan {-1 friday} -base 1710000000 -gmt 1
%%%
clock scan {next march} -base 1710000000 -gmt 1
%%%
clock scan {next 2 march} -base 1710000000 -gmt 1
%%%
clock scan {20240229} -base 1710000000 -gmt 1
%%%
clock scan {20240229T123045} -base 1710000000 -gmt 1
%%%
clock scan {20240229 123045} -base 1710000000 -gmt 1
%%%
clock scan {20240229T12:30:45} -base 1710000000 -gmt 1
%%%
clock scan {20240229T123045Z} -base 1710000000 -gmt 1
%%%
clock scan {123456} -base 1710000000 -gmt 1
%%%
clock scan {12345} -base 1710000000 -gmt 1
%%%
clock scan {1230} -base 1710000000 -gmt 1
%%%
clock scan {130} -base 1710000000 -gmt 1
%%%
clock scan {20240229 UTC} -base 1710000000 -gmt 1
%%%
clock scan {epoch} -base 1710000000 -gmt 1
%%%
clock scan {1 jan 1970 00:00 EST} -base 1710000000 -gmt 1
%%%
clock scan {1 jan 1970 00:00 EDT} -base 1710000000 -gmt 1
%%%
clock scan {1 jan 1970 est dst} -base 1710000000 -gmt 1
%%%
clock scan {12:30-0500} -base 1710000000 -gmt 1
%%%
clock scan {12:30:15-0500} -base 1710000000 -gmt 1
%%%
clock scan {12:30 +0500} -base 1710000000 -gmt 1
%%%
clock scan {jan 1} -base 1710000000 -gmt 1
%%%
clock scan {1 jan} -base 1710000000 -gmt 1
%%%
clock scan {1 jan 1970} -base 1710000000 -gmt 1
%%%
clock scan {jan 1 1970} -base 1710000000 -gmt 1
%%%
clock scan {1 jan 1970 2:00} -base 1710000000 -gmt 1
%%%
clock scan {2:00 1 jan 1970} -base 1710000000 -gmt 1
%%%
clock scan {2:00 jan 1 1970} -base 1710000000 -gmt 1
%%%
clock scan {Thu Jan 01 00:00:00 UTC 1970} -base 1710000000 -gmt 1
%%%
clock scan {Sat Nov 16 2024} -base 1710000000 -gmt 1
%%%
clock scan {sept 5} -base 1710000000 -gmt 1
%%%
clock scan {sep. 5} -base 1710000000 -gmt 1
%%%
clock scan {(comment) 1 jan (nested (x)) 1970} -base 1710000000 -gmt 1
%%%
clock scan {(open} -base 1710000000 -gmt 1
%%%
clock scan {1/2/3/4} -base 1710000000 -gmt 1
%%%
clock scan {1//2} -base 1710000000 -gmt 1
%%%
clock scan {, } -base 1710000000 -gmt 1
%%%
clock scan {x} -base 1710000000 -gmt 1
%%%
clock scan {2024-02} -base 1710000000 -gmt 1
%%%
clock scan {2024-} -base 1710000000 -gmt 1
%%%
clock scan {5 6 7} -base 1710000000 -gmt 1
%%%
clock scan {12:30 13:30} -base 1710000000 -gmt 1
%%%
clock scan {1 jan 2 jan} -base 1710000000 -gmt 1
%%%
clock scan {est est} -base 1710000000 -gmt 1
%%%
clock scan {mon tue} -base 1710000000 -gmt 1
%%%
clock scan {next mar next apr} -base 1710000000 -gmt 1
%%%
clock scan {stardate 57000.5} -base 1710000000 -gmt 1
%%%
clock scan {stardate 5} -base 1710000000 -gmt 1
%%%
clock scan {stardate} -base 1710000000 -gmt 1
%%%
clock scan {ago} -base 1710000000 -gmt 1
%%%
clock scan {1 day ago 2 days} -base 1710000000 -gmt 1
%%%
clock scan {2 days 1 week ago} -base 1710000000 -gmt 1
%%%
clock scan {hour} -base 1710000000 -gmt 1
%%%
clock scan {2 hours 30 min 5 secs} -base 1710000000 -gmt 1
%%%
clock scan {1 month} -base 1710000000 -gmt 1
%%%
clock scan {13/45/2020} -base 1710000000 -gmt 1
%%%
clock scan {0/0/0} -base 1710000000 -gmt 1
%%%
clock scan {99-1-1} -base 1710000000 -gmt 1
%%%
clock scan {38-1-1} -base 1710000000 -gmt 1
%%%
clock scan {39-1-1} -base 1710000000 -gmt 1
%%%
clock scan {100-1-1} -base 1710000000 -gmt 1
%%%
clock scan {a} -base 1710000000 -gmt 1
%%%
clock scan {b} -base 1710000000 -gmt 1
%%%
clock scan {z} -base 1710000000 -gmt 1
%%%
clock scan {12:30 z} -base 1710000000 -gmt 1
%%%
clock scan {T} -base 1710000000 -gmt 1
%%%
clock scan {1 2 3} -base 1710000000 -gmt 1
%%%
clock scan {5 jan 99} -base 1710000000 -gmt 1
%%%
clock scan {5 jan 5} -base 1710000000 -gmt 1
%%%
clock scan {99999999999} -base 1710000000 -gmt 1
%%%
clock scan {123456789012345} -base 1710000000 -gmt 1
%%%
clock scan {march} -base 1710000000 -gmt 1
%%%
clock scan {mar 5,} -base 1710000000 -gmt 1
%%%
clock scan {mar 5, 70} -base 1710000000 -gmt 1
%%%
clock scan {this week} -base 1710000000 -gmt 1
%%%
clock scan {this month} -base 1710000000 -gmt 1
%%%
clock scan {next day} -base 1710000000 -gmt 1
%%%
clock scan {next hour} -base 1710000000 -gmt 1
%%%
clock scan {12:30:45 pm est} -base 1710000000 -gmt 1
%%%
clock scan {12:30:45pm-0500} -base 1710000000 -gmt 1
%%%
clock scan {u.t.c.} -base 1710000000 -gmt 1
%%%
clock scan {é} -base 1710000000 -gmt 1
%%%
clock scan {12h} -base 1710000000 -gmt 1
%%%
clock scan {1.5} -base 1710000000 -gmt 1
%%%
clock scan {2024/02/29} -base 1710000000 -gmt 1
%%%
clock scan {31 feb 2024} -base 1710000000 -gmt 1
%%%
clock scan {1 month ago} -base 1710000000 -gmt 1
%%%
clock scan {} -base 1710000000 -gmt 1
%%%
clock scan {today} -base 1709999999 -timezone :America/New_York
%%%
clock scan {today} -base 1709999999 -timezone :Europe/Berlin
%%%
clock scan {tomorrow} -base 1709999999 -timezone :America/New_York
%%%
clock scan {tomorrow} -base 1709999999 -timezone :Europe/Berlin
%%%
clock scan {1 month} -base 1709999999 -timezone :America/New_York
%%%
clock scan {1 month} -base 1709999999 -timezone :Europe/Berlin
%%%
clock scan {next monday} -base 1709999999 -timezone :America/New_York
%%%
clock scan {next monday} -base 1709999999 -timezone :Europe/Berlin
%%%
clock scan {12:30} -base 1709999999 -timezone :America/New_York
%%%
clock scan {12:30} -base 1709999999 -timezone :Europe/Berlin
%%%
clock scan {mar 10 2:30} -base 1709999999 -timezone :America/New_York
%%%
clock scan {mar 10 2:30} -base 1709999999 -timezone :Europe/Berlin
%%%
clock scan {nov 3 1:30} -base 1709999999 -timezone :America/New_York
%%%
clock scan {nov 3 1:30} -base 1709999999 -timezone :Europe/Berlin
%%%
clock scan {1 jan 1500} -base 1709999999 -timezone :America/New_York
%%%
clock scan {1 jan 1500} -base 1709999999 -timezone :Europe/Berlin
%%%
clock scan {1 jan 1752} -base 1709999999 -timezone :America/New_York
%%%
clock scan {1 jan 1752} -base 1709999999 -timezone :Europe/Berlin
%%%
clock scan {3 days} -base 1709999999 -timezone :America/New_York
%%%
clock scan {3 days} -base 1709999999 -timezone :Europe/Berlin
%%%
clock scan {next march} -base 1709999999 -timezone :America/New_York
%%%
clock scan {next march} -base 1709999999 -timezone :Europe/Berlin
%%%
clock scan {6 months ago} -base 1709999999 -timezone :America/New_York
%%%
clock scan {6 months ago} -base 1709999999 -timezone :Europe/Berlin
%%%
clock scan {2024-03-10 02:30 est} -base 1709999999 -timezone :America/New_York
%%%
clock scan {2024-03-10 02:30 est} -base 1709999999 -timezone :Europe/Berlin
%%%
clock scan {12:00 pdt} -base 1709999999 -timezone :America/New_York
%%%
clock scan {12:00 pdt} -base 1709999999 -timezone :Europe/Berlin
%%%
clock scan {2024-02-29} -format {%Y-%m-%d} -base 1710000000 -gmt 1
%%%
clock scan {2024-02-29} -format {%Y-%m-%d} -base 1710000000 -timezone :America/New_York
%%%
clock scan {29 feb 2024} -format {%d %b %Y} -base 1710000000 -gmt 1
%%%
clock scan {29 feb 2024} -format {%d %b %Y} -base 1710000000 -timezone :America/New_York
%%%
clock scan {29 February 24} -format {%e %B %y} -base 1710000000 -gmt 1
%%%
clock scan {29 February 24} -format {%e %B %y} -base 1710000000 -timezone :America/New_York
%%%
clock scan {24-060} -format {%y-%j} -base 1710000000 -gmt 1
%%%
clock scan {24-060} -format {%y-%j} -base 1710000000 -timezone :America/New_York
%%%
clock scan {2024060} -format {%Y%j} -base 1710000000 -gmt 1
%%%
clock scan {2024060} -format {%Y%j} -base 1710000000 -timezone :America/New_York
%%%
clock scan {2024-W09-4} -format {%G-W%V-%u} -base 1710000000 -gmt 1
%%%
clock scan {2024-W09-4} -format {%G-W%V-%u} -base 1710000000 -timezone :America/New_York
%%%
clock scan {24-W09-4} -format {%g-W%V-%u} -base 1710000000 -gmt 1
%%%
clock scan {24-W09-4} -format {%g-W%V-%u} -base 1710000000 -timezone :America/New_York
%%%
clock scan {W09 4} -format {W%V %u} -base 1710000000 -gmt 1
%%%
clock scan {W09 4} -format {W%V %u} -base 1710000000 -timezone :America/New_York
%%%
clock scan {thu} -format {%a} -base 1710000000 -gmt 1
%%%
clock scan {thu} -format {%a} -base 1710000000 -timezone :America/New_York
%%%
clock scan {Thursday} -format {%A} -base 1710000000 -gmt 1
%%%
clock scan {Thursday} -format {%A} -base 1710000000 -timezone :America/New_York
%%%
clock scan {thurs} -format {%a} -base 1710000000 -gmt 1
%%%
clock scan {thurs} -format {%a} -base 1710000000 -timezone :America/New_York
%%%
clock scan {t} -format {%a} -base 1710000000 -gmt 1
%%%
clock scan {t} -format {%a} -base 1710000000 -timezone :America/New_York
%%%
clock scan {15} -format {%d} -base 1710000000 -gmt 1
%%%
clock scan {15} -format {%d} -base 1710000000 -timezone :America/New_York
%%%
clock scan {03-04} -format {%m-%d} -base 1710000000 -gmt 1
%%%
clock scan {03-04} -format {%m-%d} -base 1710000000 -timezone :America/New_York
%%%
clock scan {100} -format {%j} -base 1710000000 -gmt 1
%%%
clock scan {100} -format {%j} -base 1710000000 -timezone :America/New_York
%%%
clock scan {12:30:45} -format {%H:%M:%S} -base 1710000000 -gmt 1
%%%
clock scan {12:30:45} -format {%H:%M:%S} -base 1710000000 -timezone :America/New_York
%%%
clock scan {12:30:45 pm} -format {%I:%M:%S %p} -base 1710000000 -gmt 1
%%%
clock scan {12:30:45 pm} -format {%I:%M:%S %p} -base 1710000000 -timezone :America/New_York
%%%
clock scan {12 am} -format {%I %p} -base 1710000000 -gmt 1
%%%
clock scan {12 am} -format {%I %p} -base 1710000000 -timezone :America/New_York
%%%
clock scan {12 pm} -format {%I %p} -base 1710000000 -gmt 1
%%%
clock scan {12 pm} -format {%I %p} -base 1710000000 -timezone :America/New_York
%%%
clock scan {11pm} -format {%l%P} -base 1710000000 -gmt 1
%%%
clock scan {11pm} -format {%l%P} -base 1710000000 -timezone :America/New_York
%%%
clock scan {13:30} -format {%H:%M} -base 1710000000 -gmt 1
%%%
clock scan {13:30} -format {%H:%M} -base 1710000000 -timezone :America/New_York
%%%
clock scan {1 30} -format {%k %M} -base 1710000000 -gmt 1
%%%
clock scan {1 30} -format {%k %M} -base 1710000000 -timezone :America/New_York
%%%
clock scan {5} -format {%H} -base 1710000000 -gmt 1
%%%
clock scan {5} -format {%H} -base 1710000000 -timezone :America/New_York
%%%
clock scan {30} -format {%M} -base 1710000000 -gmt 1
%%%
clock scan {30} -format {%M} -base 1710000000 -timezone :America/New_York
%%%
clock scan {123456789} -format {%s} -base 1710000000 -gmt 1
%%%
clock scan {123456789} -format {%s} -base 1710000000 -timezone :America/New_York
%%%
clock scan {-5} -format {%s} -base 1710000000 -gmt 1
%%%
clock scan {-5} -format {%s} -base 1710000000 -timezone :America/New_York
%%%
clock scan {+5} -format {%s} -base 1710000000 -gmt 1
%%%
clock scan {+5} -format {%s} -base 1710000000 -timezone :America/New_York
%%%
clock scan {9999999999999999999} -format {%s} -base 1710000000 -gmt 1
%%%
clock scan {9999999999999999999} -format {%s} -base 1710000000 -timezone :America/New_York
%%%
clock scan {2460370} -format {%J} -base 1710000000 -gmt 1
%%%
clock scan {2460370} -format {%J} -base 1710000000 -timezone :America/New_York
%%%
clock scan {2460370 12:00} -format {%J %H:%M} -base 1710000000 -gmt 1
%%%
clock scan {2460370 12:00} -format {%J %H:%M} -base 1710000000 -timezone :America/New_York
%%%
clock scan {9999999} -format {%J} -base 1710000000 -gmt 1
%%%
clock scan {9999999} -format {%J} -base 1710000000 -timezone :America/New_York
%%%
clock scan {2024-02-29 12:30:45 +0530} -format {%Y-%m-%d %H:%M:%S %z} -base 1710000000 -gmt 1
%%%
clock scan {2024-02-29 12:30:45 +0530} -format {%Y-%m-%d %H:%M:%S %z} -base 1710000000 -timezone :America/New_York
%%%
clock scan {2024-02-29 EST} -format {%Y-%m-%d %Z} -base 1710000000 -gmt 1
%%%
clock scan {2024-02-29 EST} -format {%Y-%m-%d %Z} -base 1710000000 -timezone :America/New_York
%%%
clock scan {2024-02-29 xyzz} -format {%Y-%m-%d %Z} -base 1710000000 -gmt 1
%%%
clock scan {2024-02-29 xyzz} -format {%Y-%m-%d %Z} -base 1710000000 -timezone :America/New_York
%%%
clock scan {2024-02-29 xyz} -format {%Y-%m-%d %Z} -base 1710000000 -gmt 1
%%%
clock scan {2024-02-29 xyz} -format {%Y-%m-%d %Z} -base 1710000000 -timezone :America/New_York
%%%
clock scan {02/29/2024} -format {%D} -base 1710000000 -gmt 1
%%%
clock scan {02/29/2024} -format {%D} -base 1710000000 -timezone :America/New_York
%%%
clock scan {02/29/2024 12:30:45} -format {%x %X} -base 1710000000 -gmt 1
%%%
clock scan {02/29/2024 12:30:45} -format {%x %X} -base 1710000000 -timezone :America/New_York
%%%
clock scan {Thu Feb 29 12:30:45 2024} -format {%c} -base 1710000000 -gmt 1
%%%
clock scan {Thu Feb 29 12:30:45 2024} -format {%c} -base 1710000000 -timezone :America/New_York
%%%
clock scan {Thu Feb 29 12:30:45 EST 2024} -format {%+} -base 1710000000 -gmt 1
%%%
clock scan {Thu Feb 29 12:30:45 EST 2024} -format {%+} -base 1710000000 -timezone :America/New_York
%%%
clock scan {12:30} -format {%R} -base 1710000000 -gmt 1
%%%
clock scan {12:30} -format {%R} -base 1710000000 -timezone :America/New_York
%%%
clock scan {12:30:45} -format {%T} -base 1710000000 -gmt 1
%%%
clock scan {12:30:45} -format {%T} -base 1710000000 -timezone :America/New_York
%%%
clock scan {12:30:45 pm} -format {%r} -base 1710000000 -gmt 1
%%%
clock scan {12:30:45 pm} -format {%r} -base 1710000000 -timezone :America/New_York
%%%
clock scan {20 24 2 29} -format {%C %y %m %d} -base 1710000000 -gmt 1
%%%
clock scan {20 24 2 29} -format {%C %y %m %d} -base 1710000000 -timezone :America/New_York
%%%
clock scan {44 1 1 B.C.E.} -format {%y %m %d %EE} -base 1710000000 -gmt 1
%%%
clock scan {44 1 1 B.C.E.} -format {%y %m %d %EE} -base 1710000000 -timezone :America/New_York
%%%
clock scan {0044 03 15 BCE} -format {%Y %m %d %EE} -base 1710000000 -gmt 1
%%%
clock scan {0044 03 15 BCE} -format {%Y %m %d %EE} -base 1710000000 -timezone :America/New_York
%%%
clock scan {0044 03 15 b.c.} -format {%Y %m %d %EE} -base 1710000000 -gmt 1
%%%
clock scan {0044 03 15 b.c.} -format {%Y %m %d %EE} -base 1710000000 -timezone :America/New_York
%%%
clock scan {1500-03-01} -format {%Y-%m-%d} -base 1710000000 -gmt 1
%%%
clock scan {1500-03-01} -format {%Y-%m-%d} -base 1710000000 -timezone :America/New_York
%%%
clock scan {1582-10-10} -format {%Y-%m-%d} -base 1710000000 -gmt 1
%%%
clock scan {1582-10-10} -format {%Y-%m-%d} -base 1710000000 -timezone :America/New_York
%%%
clock scan {Stardate 78060.5} -format {%Q} -base 1710000000 -gmt 1
%%%
clock scan {Stardate 78060.5} -format {%Q} -base 1710000000 -timezone :America/New_York
%%%
clock scan {8} -format {%u} -base 1710000000 -gmt 1
%%%
clock scan {8} -format {%u} -base 1710000000 -timezone :America/New_York
%%%
clock scan {0} -format {%w} -base 1710000000 -gmt 1
%%%
clock scan {0} -format {%w} -base 1710000000 -timezone :America/New_York
%%%
clock scan {9} -format {%u} -base 1710000000 -gmt 1
%%%
clock scan {9} -format {%u} -base 1710000000 -timezone :America/New_York
%%%
clock scan {2024} -format {%Y} -base 1710000000 -gmt 1
%%%
clock scan {2024} -format {%Y} -base 1710000000 -timezone :America/New_York
%%%
clock scan {24} -format {%y} -base 1710000000 -gmt 1
%%%
clock scan {24} -format {%y} -base 1710000000 -timezone :America/New_York
%%%
clock scan {feb} -format {%b} -base 1710000000 -gmt 1
%%%
clock scan {feb} -format {%b} -base 1710000000 -timezone :America/New_York
%%%
clock scan {ju 5} -format {%b %d} -base 1710000000 -gmt 1
%%%
clock scan {ju 5} -format {%b %d} -base 1710000000 -timezone :America/New_York
%%%
clock scan {jun 5} -format {%b %d} -base 1710000000 -gmt 1
%%%
clock scan {jun 5} -format {%b %d} -base 1710000000 -timezone :America/New_York
%%%
clock scan {x} -format {%d} -base 1710000000 -gmt 1
%%%
clock scan {x} -format {%d} -base 1710000000 -timezone :America/New_York
%%%
clock scan {50%} -format {%d%%} -base 1710000000 -gmt 1
%%%
clock scan {50%} -format {%d%%} -base 1710000000 -timezone :America/New_York
%%%
clock scan {5x} -format {%d} -base 1710000000 -gmt 1
%%%
clock scan {5x} -format {%d} -base 1710000000 -timezone :America/New_York
%%%
clock scan {  5  } -format {%d} -base 1710000000 -gmt 1
%%%
clock scan {  5  } -format {%d} -base 1710000000 -timezone :America/New_York
%%%
clock scan { 5} -format {%d} -base 1710000000 -gmt 1
%%%
clock scan { 5} -format {%d} -base 1710000000 -timezone :America/New_York
%%%
clock scan {5} -format {% %d} -base 1710000000 -gmt 1
%%%
clock scan {5} -format {% %d} -base 1710000000 -timezone :America/New_York
%%%
clock scan {2024-13-40} -format {%Y-%m-%d} -base 1710000000 -gmt 1
%%%
clock scan {2024-13-40} -format {%Y-%m-%d} -base 1710000000 -timezone :America/New_York
%%%
clock scan {2024 400} -format {%Y %j} -base 1710000000 -gmt 1
%%%
clock scan {2024 400} -format {%Y %j} -base 1710000000 -timezone :America/New_York
%%%
clock scan {25:70} -format {%H:%M} -base 1710000000 -gmt 1
%%%
clock scan {25:70} -format {%H:%M} -base 1710000000 -timezone :America/New_York
%%%
clock scan {24 05 12} -format {%Oy %Om %Od} -base 1710000000 -gmt 1
%%%
clock scan {24 05 12} -format {%Oy %Om %Od} -base 1710000000 -timezone :America/New_York
%%%
clock scan {5 6} -format {%d %d} -base 1710000000 -gmt 1
%%%
clock scan {5 6} -format {%d %d} -base 1710000000 -timezone :America/New_York
%%%
clock scan {5 2 2024} -format {%d %m %Y} -base 1710000000 -gmt 1
%%%
clock scan {5 2 2024} -format {%d %m %Y} -base 1710000000 -timezone :America/New_York
%%%
clock scan {5 6 2024} -format {%d %d%t%Y} -base 1710000000 -gmt 1
%%%
clock scan {5 6 2024} -format {%d %d%t%Y} -base 1710000000 -timezone :America/New_York
%%%
clock scan {a.b} -format {a.b} -base 1710000000 -gmt 1
%%%
clock scan {a.b} -format {a.b} -base 1710000000 -timezone :America/New_York
%%%
clock scan {axb} -format {a.b} -base 1710000000 -gmt 1
%%%
clock scan {axb} -format {a.b} -base 1710000000 -timezone :America/New_York
%%%
clock scan {12 2024 5 1} -format {%H %Y %m %d} -base 1710000000 -gmt 1
%%%
clock scan {12 2024 5 1} -format {%H %Y %m %d} -base 1710000000 -timezone :America/New_York
%%%
clock scan {2024 100 2 3} -format {%Y %j %m %d} -base 1710000000 -gmt 1
%%%
clock scan {2024 100 2 3} -format {%Y %j %m %d} -base 1710000000 -timezone :America/New_York
%%%
clock scan {2024 2 3 100} -format {%Y %m %d %j} -base 1710000000 -gmt 1
%%%
clock scan {2024 2 3 100} -format {%Y %m %d %j} -base 1710000000 -timezone :America/New_York
%%%
clock scan {1} -format {%q} -base 1710000000 -gmt 1
%%%
clock scan {1} -format {%q} -base 1710000000 -timezone :America/New_York
%%%
clock scan {%q} -format {%q} -base 1710000000 -gmt 1
%%%
clock scan {%q} -format {%q} -base 1710000000 -timezone :America/New_York
%%%
clock scan {} -format {} -base 1710000000 -gmt 1
%%%
clock scan {} -format {} -base 1710000000 -timezone :America/New_York
%%%
clock scan {} -format {%n} -base 1710000000 -gmt 1
%%%
clock scan {} -format {%n} -base 1710000000 -timezone :America/New_York
%%%
clock scan {U05} -format {U%U} -base 1710000000 -gmt 1
%%%
clock scan {U05} -format {U%U} -base 1710000000 -timezone :America/New_York
%%%
clock scan {5 5} -format {%W %d} -base 1710000000 -gmt 1
%%%
clock scan {5 5} -format {%W %d} -base 1710000000 -timezone :America/New_York
%%%
clock scan {2024 2} -format {%EY %m} -base 1710000000 -gmt 1
%%%
clock scan {2024 2} -format {%EY %m} -base 1710000000 -timezone :America/New_York
%%%
clock scan {29/feb/2024} -format {%d/%b/%Y} -base 1710000000 -gmt 1
%%%
clock scan {29/feb/2024} -format {%d/%b/%Y} -base 1710000000 -timezone :America/New_York
%%%
clock add 0 1 month -gmt 1
%%%
clock add 0 1 month -timezone :America/New_York
%%%
clock add 0 -1 month -gmt 1
%%%
clock add 0 -1 month -timezone :America/New_York
%%%
clock add 0 13 months -gmt 1
%%%
clock add 0 13 months -timezone :America/New_York
%%%
clock add 0 1 year -gmt 1
%%%
clock add 0 1 year -timezone :America/New_York
%%%
clock add 0 -1 years -gmt 1
%%%
clock add 0 -1 years -timezone :America/New_York
%%%
clock add 0 4 years -gmt 1
%%%
clock add 0 4 years -timezone :America/New_York
%%%
clock add 0 1 week -gmt 1
%%%
clock add 0 1 week -timezone :America/New_York
%%%
clock add 0 -3 weeks -gmt 1
%%%
clock add 0 -3 weeks -timezone :America/New_York
%%%
clock add 0 1 day -gmt 1
%%%
clock add 0 1 day -timezone :America/New_York
%%%
clock add 0 30 days -gmt 1
%%%
clock add 0 30 days -timezone :America/New_York
%%%
clock add 0 36 hours -gmt 1
%%%
clock add 0 36 hours -timezone :America/New_York
%%%
clock add 0 90 minutes -gmt 1
%%%
clock add 0 90 minutes -timezone :America/New_York
%%%
clock add 0 -5 seconds -gmt 1
%%%
clock add 0 -5 seconds -timezone :America/New_York
%%%
clock add 0 1 month 1 day -gmt 1
%%%
clock add 0 1 month 1 day -timezone :America/New_York
%%%
clock add 0 1 day 1 month -gmt 1
%%%
clock add 0 1 day 1 month -timezone :America/New_York
%%%
clock add 1706659200 1 month -gmt 1
%%%
clock add 1706659200 1 month -timezone :America/New_York
%%%
clock add 1706659200 -1 month -gmt 1
%%%
clock add 1706659200 -1 month -timezone :America/New_York
%%%
clock add 1706659200 13 months -gmt 1
%%%
clock add 1706659200 13 months -timezone :America/New_York
%%%
clock add 1706659200 1 year -gmt 1
%%%
clock add 1706659200 1 year -timezone :America/New_York
%%%
clock add 1706659200 -1 years -gmt 1
%%%
clock add 1706659200 -1 years -timezone :America/New_York
%%%
clock add 1706659200 4 years -gmt 1
%%%
clock add 1706659200 4 years -timezone :America/New_York
%%%
clock add 1706659200 1 week -gmt 1
%%%
clock add 1706659200 1 week -timezone :America/New_York
%%%
clock add 1706659200 -3 weeks -gmt 1
%%%
clock add 1706659200 -3 weeks -timezone :America/New_York
%%%
clock add 1706659200 1 day -gmt 1
%%%
clock add 1706659200 1 day -timezone :America/New_York
%%%
clock add 1706659200 30 days -gmt 1
%%%
clock add 1706659200 30 days -timezone :America/New_York
%%%
clock add 1706659200 36 hours -gmt 1
%%%
clock add 1706659200 36 hours -timezone :America/New_York
%%%
clock add 1706659200 90 minutes -gmt 1
%%%
clock add 1706659200 90 minutes -timezone :America/New_York
%%%
clock add 1706659200 -5 seconds -gmt 1
%%%
clock add 1706659200 -5 seconds -timezone :America/New_York
%%%
clock add 1706659200 1 month 1 day -gmt 1
%%%
clock add 1706659200 1 month 1 day -timezone :America/New_York
%%%
clock add 1706659200 1 day 1 month -gmt 1
%%%
clock add 1706659200 1 day 1 month -timezone :America/New_York
%%%
clock add 1709164800 1 month -gmt 1
%%%
clock add 1709164800 1 month -timezone :America/New_York
%%%
clock add 1709164800 -1 month -gmt 1
%%%
clock add 1709164800 -1 month -timezone :America/New_York
%%%
clock add 1709164800 13 months -gmt 1
%%%
clock add 1709164800 13 months -timezone :America/New_York
%%%
clock add 1709164800 1 year -gmt 1
%%%
clock add 1709164800 1 year -timezone :America/New_York
%%%
clock add 1709164800 -1 years -gmt 1
%%%
clock add 1709164800 -1 years -timezone :America/New_York
%%%
clock add 1709164800 4 years -gmt 1
%%%
clock add 1709164800 4 years -timezone :America/New_York
%%%
clock add 1709164800 1 week -gmt 1
%%%
clock add 1709164800 1 week -timezone :America/New_York
%%%
clock add 1709164800 -3 weeks -gmt 1
%%%
clock add 1709164800 -3 weeks -timezone :America/New_York
%%%
clock add 1709164800 1 day -gmt 1
%%%
clock add 1709164800 1 day -timezone :America/New_York
%%%
clock add 1709164800 30 days -gmt 1
%%%
clock add 1709164800 30 days -timezone :America/New_York
%%%
clock add 1709164800 36 hours -gmt 1
%%%
clock add 1709164800 36 hours -timezone :America/New_York
%%%
clock add 1709164800 90 minutes -gmt 1
%%%
clock add 1709164800 90 minutes -timezone :America/New_York
%%%
clock add 1709164800 -5 seconds -gmt 1
%%%
clock add 1709164800 -5 seconds -timezone :America/New_York
%%%
clock add 1709164800 1 month 1 day -gmt 1
%%%
clock add 1709164800 1 month 1 day -timezone :America/New_York
%%%
clock add 1709164800 1 day 1 month -gmt 1
%%%
clock add 1709164800 1 day 1 month -timezone :America/New_York
%%%
clock add 1710053999 1 month -gmt 1
%%%
clock add 1710053999 1 month -timezone :America/New_York
%%%
clock add 1710053999 -1 month -gmt 1
%%%
clock add 1710053999 -1 month -timezone :America/New_York
%%%
clock add 1710053999 13 months -gmt 1
%%%
clock add 1710053999 13 months -timezone :America/New_York
%%%
clock add 1710053999 1 year -gmt 1
%%%
clock add 1710053999 1 year -timezone :America/New_York
%%%
clock add 1710053999 -1 years -gmt 1
%%%
clock add 1710053999 -1 years -timezone :America/New_York
%%%
clock add 1710053999 4 years -gmt 1
%%%
clock add 1710053999 4 years -timezone :America/New_York
%%%
clock add 1710053999 1 week -gmt 1
%%%
clock add 1710053999 1 week -timezone :America/New_York
%%%
clock add 1710053999 -3 weeks -gmt 1
%%%
clock add 1710053999 -3 weeks -timezone :America/New_York
%%%
clock add 1710053999 1 day -gmt 1
%%%
clock add 1710053999 1 day -timezone :America/New_York
%%%
clock add 1710053999 30 days -gmt 1
%%%
clock add 1710053999 30 days -timezone :America/New_York
%%%
clock add 1710053999 36 hours -gmt 1
%%%
clock add 1710053999 36 hours -timezone :America/New_York
%%%
clock add 1710053999 90 minutes -gmt 1
%%%
clock add 1710053999 90 minutes -timezone :America/New_York
%%%
clock add 1710053999 -5 seconds -gmt 1
%%%
clock add 1710053999 -5 seconds -timezone :America/New_York
%%%
clock add 1710053999 1 month 1 day -gmt 1
%%%
clock add 1710053999 1 month 1 day -timezone :America/New_York
%%%
clock add 1710053999 1 day 1 month -gmt 1
%%%
clock add 1710053999 1 day 1 month -timezone :America/New_York
%%%
clock format 1700000000 -gmt yes
%%%
clock format 1700000000 -g 1 -f %Y
%%%
clock format 0 -gmt 1 -locale en -format %J
%%%
clock format -12219292801 -gmt 1 -locale fr -format %Y-%m-%d
%%%
clock add -12219292800 -1 day -gmt 1
%%%
string is integer [clock seconds]
%%%
expr {[clock milliseconds] > 1000000}

%%%
clock scan {12:30 -5} -base 1710000000 -gmt 1
%%%
clock scan {12:30 -5 days} -base 1710000000 -gmt 1
%%%
clock scan {12:30 +5 days} -base 1710000000 -gmt 1
%%%
clock scan {-0500} -base 1710000000 -gmt 1
%%%
clock scan {+0500} -base 1710000000 -gmt 1
%%%
clock scan {1 jan 1970 12:30 -0500} -base 1710000000 -gmt 1
%%%
clock scan {1 jan 1970 -0500} -base 1710000000 -gmt 1
%%%
clock scan {12:30-5} -base 1710000000 -gmt 1
%%%
clock scan {12:30 +100} -base 1710000000 -gmt 1
%%%
clock scan {12 -5} -base 1710000000 -gmt 1
%%%
clock scan {2024-01-02 12:30 -5} -base 1710000000 -gmt 1
%%%
clock scan {12:30 -5 monday} -base 1710000000 -gmt 1
%%%
clock scan {12:30 -0500 3 days} -base 1710000000 -gmt 1
%%%
clock scan {+5} -base 1710000000 -gmt 1
%%%
clock scan {-5} -base 1710000000 -gmt 1
%%%
clock scan {12:30 5 -5} -base 1710000000 -gmt 1
%%%
clock scan {20240229 -5} -base 1710000000 -gmt 1
%%%
clock scan {12:30 - 5} -base 1710000000 -gmt 1
%%%
clock scan {12:30:10 +} -base 1710000000 -gmt 1
%%%
clock scan {1 jan é} -base 1710000000 -gmt 1
%%%
clock scan {12am+0500} -base 1710000000 -gmt 1
%%%
clock scan {(x} -base 1710000000 -gmt 1
%%%
clock scan {next 5} -base 1710000000 -gmt 1
%%%
clock scan {next -5} -base 1710000000 -gmt 1
%%%
clock scan {12:30 est -5 days} -base 1710000000 -gmt 1
%%%
clock scan {est +5} -base 1710000000 -gmt 1
%%%
clock scan {-} -base 1710000000 -gmt 1
%%%
clock scan {+ monday} -base 1710000000 -gmt 1