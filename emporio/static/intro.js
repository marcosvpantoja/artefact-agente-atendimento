/* Empório da Música: abertura da marca (ao carregar a página) e violão tocando (nova conversa).
   Gerado por docs/brand/proposta-twos/src/make_intro.py. Desenho em SVG, sem imagens. */
(function () {
  const NS = 'http://www.w3.org/2000/svg';
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const CSS = `
#teo-intro{position:fixed;inset:0;z-index:10000;display:grid;place-items:center;overflow:hidden;cursor:pointer;
 --cream:#F3EBDD;--terra:#C9653F;--ipe:#E2A93B;--bg:#F3EBDD;--fg:#2B1B12;--hole:#2B1B12;--str:#F3EBDD;--neck:#2B1B12;--head:#2F4636;--hand:#56704F;
 background:var(--bg);transition:opacity .45s ease}
#teo-intro.dark{--bg:#1E1611;--fg:#F3EBDD;--hole:#0B0705;--neck:#4A3426;--head:#4D7358;--hand:#7E9A72;--terra:#D2714A}
#teo-intro.out{opacity:0;pointer-events:none}
#teo-intro svg{overflow:visible}
#teo-intro .logo{width:min(84vw,860px)}
#teo-intro .guitar{width:min(80vw,520px);max-height:78vh;height:auto}
#teo-intro .l1,#teo-intro .l2{fill:var(--fg)}
#teo-intro .mv{transform-box:view-box;transform-origin:0 0}
#teo-intro .grain{position:absolute;inset:-50%;pointer-events:none;opacity:.22;mix-blend-mode:multiply;
 background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='220' height='220'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.9' numOctaves='3' stitchTiles='stitch'/%3E%3CfeColorMatrix values='0 0 0 0 0.17 0 0 0 0 0.1 0 0 0 0 0.07 0 0 0 1.1 -0.25'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E");
 animation:teo-g .5s steps(4) infinite}
#teo-intro.dark .grain{mix-blend-mode:screen;filter:invert(1);opacity:.1}
@keyframes teo-g{0%{transform:translate(0,0)}25%{transform:translate(-3%,2%)}50%{transform:translate(2%,-3%)}75%{transform:translate(-2%,-1%)}}`;
  const DEFS = `<svg width="0" height="0" style="position:absolute"><defs>
 <filter id="ti-boil" x="-10%" y="-10%" width="120%" height="120%"><feTurbulence class="ti-bt" type="fractalNoise" baseFrequency=".03" numOctaves="2" seed="1"/><feDisplacementMap in="SourceGraphic" scale="4"/></filter>
 <clipPath id="ti-hc"><circle r="46"/></clipPath>
 <g id="ti-n1"><ellipse cx="0" cy="0" rx="12" ry="8.5" transform="rotate(-22)"/><rect x="8" y="-46" width="4.5" height="45"/><path d="M 8,-46 C 22,-38 32,-28 26,-10 C 26,-22 18,-30 8,-33 Z"/></g>
 <g id="ti-n2"><ellipse cx="0" cy="0" rx="12" ry="8.5" transform="rotate(-22)"/><ellipse cx="34" cy="-6" rx="12" ry="8.5" transform="rotate(-22 34 -6)"/><rect x="8" y="-46" width="4.5" height="45"/><rect x="42" y="-52" width="4.5" height="45"/><path d="M 8,-46 L 46.5,-52 L 46.5,-42 L 8,-36 Z"/></g>
</defs></svg>`;
  const LOGO = `<svg class="logo" viewBox="-60 -1500 7461 2200" aria-label="Empório da Música" role="img">
 <mask id="ti-m" maskUnits="userSpaceOnUse" x="-4000" y="-6000" width="16000" height="12000">
  <rect x="-4000" y="-6000" width="16000" height="12000" fill="#fff"/><circle cx="6817" cy="-450" r="291.40000000000003" fill="#000"/></mask>
 <g mask="url(#ti-m)"><g class="l1"><path transform="translate(0,0) scale(1,-1)" d="M931 576Q931 493 887.5 447.5Q844 402 766 402H282V534H490Q548 534 548 595Q548 668 523.5 699.0Q499 730 467 730Q441 730 419.5 713.0Q398 696 385.0 658.0Q372 620 372 556Q372 402 438.5 327.5Q505 253 617 253Q667 253 720.0 270.0Q773 287 816 322Q840 342 856.0 349.5Q872 357 885 357Q902 357 914.0 343.0Q926 329 926 297Q926 215 875.0 142.5Q824 70 729.5 25.0Q635 -20 506 -20Q362 -20 255.0 37.0Q148 94 89.0 197.5Q30 301 30 439Q30 575 85.5 683.0Q141 791 250.5 853.5Q360 916 520 916Q649 916 741.0 869.5Q833 823 882.0 745.5Q931 668 931 576Z"/></g><g class="l1"><path transform="translate(956,0) scale(1,-1)" d="M491 833V266Q491 214 495.0 194.0Q499 174 511 163L523 152Q555 123 555 81Q555 0 481 0H120Q82 0 59.5 21.5Q37 43 37 81Q37 110 48.0 128.5Q59 147 80 164L90 173Q101 182 106.5 199.5Q112 217 112 266V557Q112 596 104.5 612.0Q97 628 80 639L71 645Q47 661 37.0 677.0Q27 693 27 718Q27 747 44.0 768.0Q61 789 104 807L283 880Q334 901 363.0 908.5Q392 916 417 916Q454 916 472.5 893.0Q491 870 491 833ZM460 569 393 651 431 692Q549 820 639.5 868.0Q730 916 810 916Q923 916 987.0 838.0Q1051 760 1051 620V266Q1051 214 1055.0 194.0Q1059 174 1071 163L1083 152Q1115 123 1115 81Q1115 0 1041 0H682Q608 0 608 81Q608 123 640 152L652 163Q664 174 668.0 194.0Q672 214 672 266V524Q672 580 650.5 609.5Q629 639 588 639Q561 639 535.5 628.0Q510 617 488 596ZM1019 569 953 650 992 691Q1110 816 1195.5 866.0Q1281 916 1364 916Q1471 916 1520.5 852.0Q1570 788 1581 677L1623 266Q1628 218 1631.5 200.5Q1635 183 1645 173L1655 164Q1675 146 1687.0 128.0Q1699 110 1699 81Q1699 43 1676.5 21.5Q1654 0 1616 0H1252Q1178 0 1178 81Q1178 122 1211 152L1223 163Q1235 174 1241.5 192.0Q1248 210 1243 256L1213 523Q1206 581 1189.0 610.0Q1172 639 1134 639Q1113 639 1092.0 628.0Q1071 617 1048 596Z"/></g><g class="l1"><path transform="translate(2659,0) scale(1,-1)" d="M457 833V751L474 715V-200Q474 -249 479.5 -266.0Q485 -283 496 -293L506 -302Q526 -319 537.5 -337.5Q549 -356 549 -385Q549 -422 526.5 -444.0Q504 -466 466 -466H103Q65 -466 42.5 -444.5Q20 -423 20 -385Q20 -356 31.5 -338.0Q43 -320 63 -302L73 -293Q84 -284 89.5 -266.5Q95 -249 95 -200V557Q95 596 87.5 612.0Q80 628 63 639L54 645Q30 661 20.0 677.0Q10 693 10 718Q10 747 27.0 767.5Q44 788 87 807L240 875Q292 898 324.5 907.0Q357 916 381 916Q419 916 438.0 893.0Q457 870 457 833ZM410 564 345 638Q419 768 511.5 842.0Q604 916 729 916Q832 916 909.5 862.0Q987 808 1030.5 709.5Q1074 611 1074 476Q1074 317 1018.5 204.5Q963 92 864.5 33.0Q766 -26 635 -26Q532 -26 456.0 21.0Q380 68 322 164L424 288Q456 224 487.0 201.0Q518 178 556 178Q594 178 622.5 207.0Q651 236 667.0 292.5Q683 349 683 431Q683 520 665.0 575.5Q647 631 616.0 657.5Q585 684 544 684Q504 684 470.0 656.5Q436 629 410 564Z"/></g><g class="l1"><path transform="translate(3768,0) scale(1,-1)" d="M530 916Q678 916 787.0 856.0Q896 796 956.0 690.0Q1016 584 1016 445Q1016 318 953.5 213.0Q891 108 778.5 45.5Q666 -17 516 -17Q369 -17 259.5 43.0Q150 103 90.0 209.0Q30 315 30 454Q30 582 92.5 686.5Q155 791 267.5 853.5Q380 916 530 916ZM595 171Q621 178 634.0 211.0Q647 244 643.0 308.0Q639 372 613 473Q588 575 560.5 633.0Q533 691 505.0 713.0Q477 735 451 728Q425 721 412.0 688.0Q399 655 403.5 591.0Q408 527 433 426Q459 325 486.0 266.5Q513 208 541.0 186.0Q569 164 595 171ZM501 1247Q536 1332 583.5 1381.0Q631 1430 707 1416Q772 1404 804.5 1350.5Q837 1297 827 1238Q817 1180 782.0 1142.0Q747 1104 673 1066L541 998Q516 985 488.5 986.0Q461 987 445 1005Q427 1026 430.5 1051.5Q434 1077 446 1105Z"/></g><g class="l1"><path transform="translate(4815,0) scale(1,-1)" d="M452 486Q452 636 485.5 731.0Q519 826 577.0 871.0Q635 916 710 916Q799 916 848.5 855.5Q898 795 898 673Q898 552 852.5 495.5Q807 439 733 439Q655 439 616.0 475.0Q577 511 577 574V615Q577 640 569.0 651.5Q561 663 545 663Q529 663 516.5 646.5Q504 630 497.5 597.0Q491 564 491 514ZM468 821 491 642V266Q491 222 502.0 200.0Q513 178 539 173L592 164Q627 158 643.0 135.5Q659 113 659 81Q659 45 637.0 22.5Q615 0 573 0H120Q82 0 59.5 21.5Q37 43 37 81Q37 110 48.0 128.5Q59 147 80 164L90 173Q101 183 106.5 200.0Q112 217 112 266V557Q112 596 104.5 612.0Q97 628 80 639L71 645Q47 661 37.0 677.0Q27 693 27 718Q27 747 44.5 768.5Q62 790 104 807L292 884Q333 901 361.5 908.5Q390 916 408 916Q433 916 447.0 897.0Q461 878 468 821Z"/></g><g class="l1"><path transform="translate(5718,0) scale(1,-1)" d="M491 833V266Q491 218 496.5 200.5Q502 183 513 173L523 164Q543 148 554.5 129.0Q566 110 566 81Q566 43 543.5 21.5Q521 0 483 0H120Q81 0 59.0 21.5Q37 43 37 81Q37 110 48.0 129.0Q59 148 80 164L90 173Q101 183 106.5 200.5Q112 218 112 266V557Q112 596 104.5 612.0Q97 628 80 639L71 645Q47 661 37.0 677.0Q27 693 27 718Q27 747 44.0 768.0Q61 789 104 807L283 880Q334 901 363.0 908.5Q392 916 417 916Q454 916 472.5 893.0Q491 870 491 833ZM299 977Q199 977 141.5 1031.0Q84 1085 84 1177Q84 1269 141.5 1323.0Q199 1377 299 1377Q399 1377 456.5 1323.0Q514 1269 514 1177Q514 1085 456.5 1031.0Q399 977 299 977Z"/></g><g class="l1"><path transform="translate(6294,0) scale(1,-1)" d="M530 916Q678 916 787.0 856.0Q896 796 956.0 690.0Q1016 584 1016 445Q1016 318 953.5 213.0Q891 108 778.5 45.5Q666 -17 516 -17Q369 -17 259.5 43.0Q150 103 90.0 209.0Q30 315 30 454Q30 582 92.5 686.5Q155 791 267.5 853.5Q380 916 530 916Z"/></g></g>
 <g transform="translate(3791,560) scale(0.385)"><g class="l2"><path transform="translate(0,0) scale(1,-1)" d="M649 199 630 200V1151Q630 1190 622.5 1206.0Q615 1222 598 1233L589 1239Q565 1255 555.0 1271.0Q545 1287 545 1312Q545 1341 562.0 1362.0Q579 1383 622 1401L801 1474Q852 1495 881.0 1502.5Q910 1510 935 1510Q972 1510 990.5 1487.0Q1009 1464 1009 1427V266Q1009 217 1015.0 200.0Q1021 183 1031 173L1041 164Q1061 146 1072.5 128.0Q1084 110 1084 81Q1084 43 1061.5 21.5Q1039 0 1001 0H810Q747 0 698.0 47.0Q649 94 649 155ZM30 417Q30 576 85.5 687.5Q141 799 240.0 857.5Q339 916 469 916Q573 916 648.5 869.0Q724 822 782 726L680 602Q649 666 617.5 689.0Q586 712 548 712Q510 712 481.5 683.5Q453 655 437.0 599.5Q421 544 421 462Q421 375 439.0 319.5Q457 264 488.5 238.0Q520 212 560 212Q600 212 634.0 240.0Q668 268 694 332L759 258Q685 128 592.5 54.0Q500 -20 375 -20Q273 -20 195.0 33.5Q117 87 73.5 185.5Q30 284 30 417Z"/><path transform="translate(1094,0) scale(1,-1)" d="M556 160V188L521 190V704Q521 738 506.5 758.0Q492 778 464 778Q445 778 430.0 767.5Q415 757 415 738V691Q415 610 366.0 567.5Q317 525 225 525Q139 525 99.0 561.5Q59 598 59 662Q59 727 112.0 785.0Q165 843 271.0 879.5Q377 916 535 916Q728 916 814.0 845.0Q900 774 900 650V259Q900 246 906.5 234.5Q913 223 931 223Q940 223 946.5 226.0Q953 229 959 233Q964 236 970.5 238.5Q977 241 985 241Q1005 241 1016.0 222.5Q1027 204 1027 179Q1027 132 998.0 86.0Q969 40 915.5 10.0Q862 -20 788 -20Q689 -20 622.5 31.0Q556 82 556 160ZM29 207Q29 344 139.5 420.0Q250 496 444 496Q486 496 522.0 491.0Q558 486 580 476L543 363Q527 374 514.0 378.0Q501 382 483 382Q449 382 428.5 355.5Q408 329 408 285Q408 241 429.5 216.0Q451 191 490 191Q513 191 531.0 200.0Q549 209 556 219L578 109Q541 48 462.5 14.0Q384 -20 293 -20Q169 -20 99.0 44.0Q29 108 29 207Z"/><path transform="translate(2452,0) scale(1,-1)" d="M491 833V266Q491 214 495.0 194.0Q499 174 511 163L523 152Q555 123 555 81Q555 0 481 0H120Q82 0 59.5 21.5Q37 43 37 81Q37 110 48.0 128.5Q59 147 80 164L90 173Q101 182 106.5 199.5Q112 217 112 266V557Q112 596 104.5 612.0Q97 628 80 639L71 645Q47 661 37.0 677.0Q27 693 27 718Q27 747 44.0 768.0Q61 789 104 807L283 880Q334 901 363.0 908.5Q392 916 417 916Q454 916 472.5 893.0Q491 870 491 833ZM460 569 393 651 431 692Q549 820 639.5 868.0Q730 916 810 916Q923 916 987.0 838.0Q1051 760 1051 620V266Q1051 214 1055.0 194.0Q1059 174 1071 163L1083 152Q1115 123 1115 81Q1115 0 1041 0H682Q608 0 608 81Q608 123 640 152L652 163Q664 174 668.0 194.0Q672 214 672 266V524Q672 580 650.5 609.5Q629 639 588 639Q561 639 535.5 628.0Q510 617 488 596ZM1019 569 953 650 992 691Q1110 816 1195.5 866.0Q1281 916 1364 916Q1471 916 1520.5 852.0Q1570 788 1581 677L1623 266Q1628 218 1631.5 200.5Q1635 183 1645 173L1655 164Q1675 146 1687.0 128.0Q1699 110 1699 81Q1699 43 1676.5 21.5Q1654 0 1616 0H1252Q1178 0 1178 81Q1178 122 1211 152L1223 163Q1235 174 1241.5 192.0Q1248 210 1243 256L1213 523Q1206 581 1189.0 610.0Q1172 639 1134 639Q1113 639 1092.0 628.0Q1071 617 1048 596Z"/><path transform="translate(4155,0) scale(1,-1)" d="M653 165V198L642 200V557Q642 596 634.5 612.0Q627 628 610 639L601 645Q577 661 567.0 677.0Q557 693 557 718Q557 747 574.0 768.0Q591 789 634 807L813 880Q864 901 893.0 908.5Q922 916 947 916Q984 916 1002.5 893.0Q1021 870 1021 833V266Q1021 217 1026.5 199.5Q1032 182 1043 173L1053 164Q1074 147 1085.0 128.5Q1096 110 1096 81Q1096 43 1073.5 21.5Q1051 0 1013 0H822Q741 0 697.0 47.5Q653 95 653 165ZM92 270V557Q92 596 84.5 612.0Q77 628 60 639L51 645Q27 661 17.0 677.0Q7 693 7 718Q7 747 24.0 768.0Q41 789 84 807L263 880Q314 901 343.0 908.5Q372 916 397 916Q434 916 452.5 893.0Q471 870 471 833V366Q471 310 492.0 280.5Q513 251 550 251Q576 251 599.5 262.0Q623 273 645 294L673 321L740 233L702 192Q587 68 498.0 21.0Q409 -26 328 -26Q218 -26 155.0 52.5Q92 131 92 270ZM550 1247Q585 1332 632.5 1381.0Q680 1430 756 1416Q821 1404 853.5 1350.5Q886 1297 876 1238Q866 1180 831.0 1142.0Q796 1104 722 1066L590 998Q565 985 537.5 986.0Q510 987 494 1005Q476 1026 479.5 1051.5Q483 1077 495 1105Z"/><path transform="translate(5261,0) scale(1,-1)" d="M423 126Q468 126 487.5 143.0Q507 160 507 182Q507 196 500.5 208.0Q494 220 474.0 231.5Q454 243 414 253Q257 295 171.0 341.5Q85 388 51.5 450.5Q18 513 18 602Q18 742 113.0 829.0Q208 916 404 916Q461 916 499.5 905.5Q538 895 565.5 884.5Q593 874 615 874Q634 874 648.5 884.5Q663 895 679.0 905.5Q695 916 718 916Q744 916 764.5 898.5Q785 881 798 831L818 751Q835 686 826.5 641.0Q818 596 780 581Q740 565 702.5 579.5Q665 594 635 634Q598 684 564.0 712.5Q530 741 497.5 753.0Q465 765 432 765Q387 765 365.5 745.5Q344 726 344 701Q344 682 355.0 666.5Q366 651 397.0 637.5Q428 624 486 611Q592 588 669.5 547.5Q747 507 789.5 443.0Q832 379 832 285Q832 189 782.5 119.5Q733 50 645.5 12.0Q558 -26 445 -26Q377 -26 340.5 -16.0Q304 -6 285.0 4.5Q266 15 250 15Q233 15 218.5 4.5Q204 -6 188.0 -16.0Q172 -26 151 -26Q124 -26 108.5 -8.5Q93 9 85 53L67 158Q56 225 64.5 262.0Q73 299 115 309Q152 318 187.0 301.0Q222 284 256 237Q305 171 339.5 148.5Q374 126 423 126Z"/><path transform="translate(6123,0) scale(1,-1)" d="M491 833V266Q491 218 496.5 200.5Q502 183 513 173L523 164Q543 148 554.5 129.0Q566 110 566 81Q566 43 543.5 21.5Q521 0 483 0H120Q81 0 59.0 21.5Q37 43 37 81Q37 110 48.0 129.0Q59 148 80 164L90 173Q101 183 106.5 200.5Q112 218 112 266V557Q112 596 104.5 612.0Q97 628 80 639L71 645Q47 661 37.0 677.0Q27 693 27 718Q27 747 44.0 768.0Q61 789 104 807L283 880Q334 901 363.0 908.5Q392 916 417 916Q454 916 472.5 893.0Q491 870 491 833ZM299 977Q199 977 141.5 1031.0Q84 1085 84 1177Q84 1269 141.5 1323.0Q199 1377 299 1377Q399 1377 456.5 1323.0Q514 1269 514 1177Q514 1085 456.5 1031.0Q399 977 299 977Z"/><path transform="translate(6699,0) scale(1,-1)" d="M894 637Q894 553 843.5 506.0Q793 459 710 459Q625 459 583.5 505.5Q542 552 542 625V654Q542 692 526.0 711.0Q510 730 478 730Q446 730 419.5 711.0Q393 692 377.5 653.0Q362 614 362 554Q362 458 395.5 394.0Q429 330 485.5 298.5Q542 267 611 267Q670 267 710.5 279.0Q751 291 789 322Q817 345 831.5 351.0Q846 357 859 357Q876 357 887.5 343.0Q899 329 899 297Q899 212 849.0 140.0Q799 68 707.5 24.0Q616 -20 492 -20Q362 -20 257.0 36.0Q152 92 91.0 195.0Q30 298 30 439Q30 573 88.5 681.0Q147 789 255.0 852.5Q363 916 510 916Q629 916 715.0 878.0Q801 840 847.5 776.5Q894 713 894 637Z"/><path transform="translate(7629,0) scale(1,-1)" d="M556 160V188L521 190V704Q521 738 506.5 758.0Q492 778 464 778Q445 778 430.0 767.5Q415 757 415 738V691Q415 610 366.0 567.5Q317 525 225 525Q139 525 99.0 561.5Q59 598 59 662Q59 727 112.0 785.0Q165 843 271.0 879.5Q377 916 535 916Q728 916 814.0 845.0Q900 774 900 650V259Q900 246 906.5 234.5Q913 223 931 223Q940 223 946.5 226.0Q953 229 959 233Q964 236 970.5 238.5Q977 241 985 241Q1005 241 1016.0 222.5Q1027 204 1027 179Q1027 132 998.0 86.0Q969 40 915.5 10.0Q862 -20 788 -20Q689 -20 622.5 31.0Q556 82 556 160ZM29 207Q29 344 139.5 420.0Q250 496 444 496Q486 496 522.0 491.0Q558 486 580 476L543 363Q527 374 514.0 378.0Q501 382 483 382Q449 382 428.5 355.5Q408 329 408 285Q408 241 429.5 216.0Q451 191 490 191Q513 191 531.0 200.0Q549 209 556 219L578 109Q541 48 462.5 14.0Q384 -20 293 -20Q169 -20 99.0 44.0Q29 108 29 207Z"/><path transform="translate(8642,0) scale(1,-1)" d="M289 -30Q225 -30 174.5 1.5Q124 33 95.0 85.0Q66 137 66 200Q66 264 95.0 315.0Q124 366 174.5 396.5Q225 427 289 427Q355 427 405.5 396.5Q456 366 485.0 315.0Q514 264 514 200Q514 137 485.0 85.0Q456 33 405.5 1.5Q355 -30 289 -30Z"/></g></g>
 <g filter="url(#ti-boil)"><g class="notes"></g><g class="gs mv"><g class="gbody">
 <rect x="-17" y="-310" width="34" height="240" rx="6" fill="var(--neck)"/>
 <rect x="-30" y="-382" width="60" height="84" rx="20" fill="var(--head)"/>
 <g fill="var(--ipe)"><circle cx="-38" cy="-366" r="7"/><circle cx="-38" cy="-340" r="7"/><circle cx="-38" cy="-314" r="7"/><circle cx="38" cy="-366" r="7"/><circle cx="38" cy="-340" r="7"/><circle cx="38" cy="-314" r="7"/></g>
 <g stroke="var(--str)" stroke-width="3" opacity=".5"><line x1="-17" x2="17" y1="-260" y2="-260"/><line x1="-17" x2="17" y1="-215" y2="-215"/><line x1="-17" x2="17" y1="-173" y2="-173"/><line x1="-17" x2="17" y1="-134" y2="-134"/></g>
 <g fill="var(--terra)"><ellipse cx="0" cy="-40" rx="88" ry="78"/><ellipse cx="0" cy="100" rx="112" ry="100"/><rect x="-70" y="-20" width="140" height="80"/></g>
 <path d="M 40,-80 C 70,-60 80,-10 60,20" fill="none" stroke="var(--str)" stroke-width="6" stroke-linecap="round" opacity=".35"/>
 <rect x="-40" y="112" width="80" height="16" rx="8" fill="var(--hole)"/>
</g><g class="ghole"><circle r="42" fill="none" stroke="var(--terra)" stroke-width="5"/><circle r="34" fill="var(--hole)"/><g clip-path="url(#ti-hc)" stroke="var(--str)" stroke-width="2.2"><line x1="-12" x2="-12" y1="-46" y2="46"/><line x1="-7.2" x2="-7.2" y1="-46" y2="46"/><line x1="-2.4" x2="-2.4" y1="-46" y2="46"/><line x1="2.4" x2="2.4" y1="-46" y2="46"/><line x1="7.2" x2="7.2" y1="-46" y2="46"/><line x1="12" x2="12" y1="-46" y2="46"/></g></g><g class="gstr" stroke="var(--str)" stroke-width="2.2" fill="none"></g></g></g></svg>`;
  const GUITAR = `<svg class="guitar" viewBox="-340 -440 680 700" aria-label="Violão tocando" role="img">
 <g filter="url(#ti-boil)"><g class="notes"></g><g class="g1"><g class="gbody">
 <rect x="-17" y="-310" width="34" height="240" rx="6" fill="var(--neck)"/>
 <rect x="-30" y="-382" width="60" height="84" rx="20" fill="var(--head)"/>
 <g fill="var(--ipe)"><circle cx="-38" cy="-366" r="7"/><circle cx="-38" cy="-340" r="7"/><circle cx="-38" cy="-314" r="7"/><circle cx="38" cy="-366" r="7"/><circle cx="38" cy="-340" r="7"/><circle cx="38" cy="-314" r="7"/></g>
 <g stroke="var(--str)" stroke-width="3" opacity=".5"><line x1="-17" x2="17" y1="-260" y2="-260"/><line x1="-17" x2="17" y1="-215" y2="-215"/><line x1="-17" x2="17" y1="-173" y2="-173"/><line x1="-17" x2="17" y1="-134" y2="-134"/></g>
 <g fill="var(--terra)"><ellipse cx="0" cy="-40" rx="88" ry="78"/><ellipse cx="0" cy="100" rx="112" ry="100"/><rect x="-70" y="-20" width="140" height="80"/></g>
 <path d="M 40,-80 C 70,-60 80,-10 60,20" fill="none" stroke="var(--str)" stroke-width="6" stroke-linecap="round" opacity=".35"/>
 <rect x="-40" y="112" width="80" height="16" rx="8" fill="var(--hole)"/>
</g><g class="ghole"><circle r="42" fill="none" stroke="var(--terra)" stroke-width="5"/><circle r="34" fill="var(--hole)"/><g clip-path="url(#ti-hc)" stroke="var(--str)" stroke-width="2.2"><line x1="-12" x2="-12" y1="-46" y2="46"/><line x1="-7.2" x2="-7.2" y1="-46" y2="46"/><line x1="-2.4" x2="-2.4" y1="-46" y2="46"/><line x1="2.4" x2="2.4" y1="-46" y2="46"/><line x1="7.2" x2="7.2" y1="-46" y2="46"/><line x1="12" x2="12" y1="-46" y2="46"/></g></g><g class="gstr" stroke="var(--str)" stroke-width="2.2" fill="none"></g></g>
  <g class="hand"><path d="M 0,0 C 18,-20 52,-18 62,4 C 70,22 50,40 24,38 C 6,36 -6,18 0,0 Z" fill="var(--hand)"/></g></g></svg>`;

  function isDark() {
    if (document.body && document.body.classList.contains('dark')) return true;
    let saved = null; try { saved = localStorage.getItem('teo-theme'); } catch (e) {}
    return saved ? saved === 'dark' : true;  // tema escuro é o padrão (D-62)
  }
  function overlay(html) {
    if (!document.getElementById('teo-intro-css')) {
      const s = document.createElement('style'); s.id = 'teo-intro-css'; s.textContent = CSS; document.head.appendChild(s);
    }
    const old = document.getElementById('teo-intro'); if (old) old.remove();
    const o = document.createElement('div'); o.id = 'teo-intro'; if (isDark()) o.classList.add('dark');
    o.innerHTML = DEFS + '<div class="grain"></div>' + html;
    document.body.appendChild(o);
    return o;
  }
  // ---- animação comum: cordas vibrando, notas subindo, contorno "fervendo" ----
  function strings(root) {
    const xs = [-12, -7.2, -2.4, 2.4, 7.2, 12];
    return [...root.querySelectorAll('.gstr')].map(el => xs.map(x => {
      const p = document.createElementNS(NS, 'path'); el.appendChild(p); return { p, x, a: 0 }; }));
  }
  const COL = ['var(--ipe)', 'var(--head)', 'var(--terra)', 'var(--fg)'];
  function note(layer, x, y, k) {
    const u = document.createElementNS(NS, 'use');
    u.setAttribute('href', Math.random() < .45 ? '#ti-n2' : '#ti-n1');
    u.setAttribute('fill', COL[Math.random() * COL.length | 0]); layer.appendChild(u);
    const dx = (40 + Math.random() * 150) * k * (Math.random() < .3 ? -1 : 1), up = (230 + Math.random() * 90) * k,
          r = Math.random() * 30 - 15, w = 12 * k;
    u.style.transformBox = 'view-box'; u.style.transformOrigin = '0 0';
    u.animate([{ transform: `translate(${x}px,${y}px) scale(0)` },
      { transform: `translate(${x + dx * .25 + w}px,${y - up * .3}px) rotate(${r}deg) scale(${k})`, offset: .25 },
      { transform: `translate(${x + dx * .6 - w}px,${y - up * .65}px) rotate(${-r}deg) scale(${k})`, opacity: 1, offset: .8 },
      { transform: `translate(${x + dx}px,${y - up}px) rotate(${r}deg) scale(${k * .7})`, opacity: 0 }],
      { duration: 2800, easing: 'ease-out' }).onfinish = () => u.remove();
  }
  function run(o, total, tick) {
    let seed = 1, t0 = performance.now(), done = false, raf;
    const boil = setInterval(() => { seed = seed % 5 + 1; o.querySelectorAll('.ti-bt').forEach(t => t.setAttribute('seed', seed)); }, 125);
    const S = strings(o);
    function frame(now) {
      if (done) return;
      tick((now - t0) / 1000, S);
      S.forEach(gs => gs.forEach(s => { s.a *= .93; const off = Math.sin(now / 16 + s.x) * s.a;
        s.p.setAttribute('d', `M ${s.x * 1.6},120 Q ${s.x * 1.25 + off},-90 ${s.x * .9},-300`); }));
      raf = requestAnimationFrame(frame);
    }
    raf = requestAnimationFrame(frame);
    function close() {
      if (done) return; done = true; clearInterval(boil); cancelAnimationFrame(raf);
      o.classList.add('out'); setTimeout(() => o.remove(), 500);
    }
    o.addEventListener('click', close);   // um clique pula a animação
    setTimeout(close, reduce ? 600 : total);
  }
  const strum = gs => gs.forEach((s, i) => setTimeout(() => s.a = 6, i * 30));

  // ---- 1) abertura da marca: violão tocando -> câmera entra na boca -> ela vira o "o" ----
  function splash() {
    const o = overlay(LOGO), gs = o.querySelector('.gs'), notes = o.querySelector('.notes');
    const CX = 6817, CY = -450, K = 6.2, P0 = { x: 3700, y: -380, s: 3.4, r: -28 };
    const tf = p => `translate(${p.x}px,${p.y}px) rotate(${p.r}deg) scale(${p.s})`;
    const E = { duration: reduce ? 1 : 4400, fill: 'both' };
    gs.animate([{ transform: tf({ ...P0, s: 0 }) }, { transform: tf(P0), offset: .1, easing: 'ease-in-out' },
      { transform: tf({ ...P0, r: -24 }), offset: .42, easing: 'cubic-bezier(.7,0,.2,1)' },
      { transform: tf({ x: CX, y: CY, s: K, r: 0 }), offset: .66 }, { transform: tf({ x: CX, y: CY, s: K, r: 0 }) }], E);
    gs.querySelector('.gbody').animate([{ opacity: 1 }, { opacity: 1, offset: .5 }, { opacity: 0, offset: .64 }, { opacity: 0 }], E);
    gs.querySelector('.gstr').animate([{ opacity: 1 }, { opacity: 1, offset: .5 }, { opacity: 0, offset: .6 }, { opacity: 0 }], E);
    o.querySelectorAll('.l1').forEach((l, i) => l.animate([{ transform: 'translateY(300px)', opacity: 0 },
      { transform: 'translateY(300px)', opacity: 0, offset: .6 },
      { transform: 'translateY(0)', opacity: 1, offset: .78 + i * .012, easing: 'cubic-bezier(.2,.9,.3,1.2)' },
      { transform: 'translateY(0)', opacity: 1 }], { ...E, easing: 'linear' }));
    o.querySelector('.l2').animate([{ opacity: 0, transform: 'translateY(200px)' }, { opacity: 0, transform: 'translateY(200px)', offset: .8 },
      { opacity: 1, transform: 'translateY(0)', offset: .92 }, { opacity: 1, transform: 'translateY(0)' }], E);
    let beat = -1;
    run(o, 5200, (t, S) => { const b = Math.floor(t / .5);
      if (!reduce && t > .4 && t < 2.2 && b !== beat) { beat = b; strum(S[0]);
        note(notes, P0.x + 40, P0.y - 60, 5); setTimeout(() => note(notes, P0.x + 20, P0.y - 60, 5), 180); } });
  }

  // ---- 2) nova conversa: o violão toca alguns acordes ----
  function guitar() {
    const o = overlay(GUITAR), g1 = o.querySelector('.g1'), hand = o.querySelector('.hand'), notes = o.querySelector('.notes');
    const svg = o.querySelector('svg.guitar');
    svg.animate([{ transform: 'scale(.6) rotate(8deg)', opacity: 0 }, { transform: 'scale(1) rotate(0)', opacity: 1, offset: .15 },
      { transform: 'scale(1)', opacity: 1, offset: .85 }, { transform: 'scale(.9)', opacity: 1 }],
      { duration: 2800, easing: 'cubic-bezier(.2,.9,.3,1.1)', fill: 'both' });
    let beat = -1;
    run(o, 2800, (t, S) => {
      const b = Math.floor(t / .6), ph = (t % .6) / .6;
      if (!reduce && b !== beat && t < 2.2) { beat = b; strum(S[0]); note(notes, 20, -30, 1); setTimeout(() => note(notes, 10, -30, 1), 220); }
      const sway = Math.sin(t * Math.PI / 1.2) * 3 - 28;
      g1.setAttribute('transform', `rotate(${sway})`);
      const a = sway * Math.PI / 180, hx = Math.sin(ph * Math.PI) * -30 + 8, hy = 78;
      hand.setAttribute('transform', `translate(${hx * Math.cos(a) - hy * Math.sin(a) - 30},${hx * Math.sin(a) + hy * Math.cos(a) - 10}) rotate(${sway + 8}) translate(0,-6)`);
    });
  }

  window.teoIntro = { splash, guitar };
  if (document.body) splash(); else document.addEventListener('DOMContentLoaded', splash);
})();
