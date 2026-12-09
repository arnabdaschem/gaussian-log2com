#!/usr/bin/env perl
# log2com.pl - write a new Gaussian command file from the last geometry in a predecessor .log file
#
# Version 1.0.0
# https://github.com/arnabdaschem/gaussian-log2com
# Copyright (c) 2026 Arnab Das
# SPDX-License-Identifier: MIT
#
# Usage:
#     perl log2com.pl old.log template.com new.com
#
# template.com can be any normal Gaussian input, for example your
# previous geom=check job. The script:
#   - removes geom=check / geom=(check,newredundant) from the route,
#   - inserts the coordinates right after the charge/multiplicity line
#     ("0 1" or "0,1"), replacing any coordinates already there,
#   - leaves everything else (Link 0 lines, title, ModRedundant lines,
#     basis set lines) unchanged.
# Alternatively, put a line containing only GEOMETRY in the template where
# the coordinates should go.
#
# The geometry is taken from the last "Input orientation:" block in the log
# (or the last "Standard orientation:" block if there is none, e.g. with
# Z-matrix input). For a finished optimization this is the optimized
# geometry; for a job that stopped early it is the last geometry reached.

use strict;
use warnings;

my $usage = "Usage: perl log2com.pl old.log template.com new.com\n";
if (@ARGV && $ARGV[0] =~ /^(-h|--help)$/) { print $usage; exit 0; }
die $usage unless @ARGV == 3;
my ($log, $template, $out) = @ARGV;

# Refuse to overwrite the log or the template by accident
for my $in ($log, $template) {
    my @a = stat $in;
    my @b = stat $out;
    die "new.com ($out) is the same file as $in; choose a different name\n"
        if @a && @b && $a[0] == $b[0] && $a[1] == $b[1];
}

# Element symbols for atomic numbers 1-118 (index 0 is unused)
my @elements = qw(
    X
    H                                                                   He
    Li Be                                              B  C  N  O  F  Ne
    Na Mg                                              Al Si P  S  Cl Ar
    K  Ca Sc Ti V  Cr Mn Fe Co Ni Cu Zn                Ga Ge As Se Br Kr
    Rb Sr Y  Zr Nb Mo Tc Ru Rh Pd Ag Cd                In Sn Sb Te I  Xe
    Cs Ba
          La Ce Pr Nd Pm Sm Eu Gd Tb Dy Ho Er Tm Yb Lu
             Hf Ta W  Re Os Ir Pt Au Hg                Tl Pb Bi Po At Rn
    Fr Ra
          Ac Th Pa U  Np Pu Am Cm Bk Cf Es Fm Md No Lr
             Rf Db Sg Bh Hs Mt Ds Rg Cn                Nh Fl Mc Lv Ts Og
);
die "Internal error: element table has wrong length\n" unless @elements == 119;
my %sym = map { $_ => $elements[$_] } 1 .. 118;

# ---- 1. last geometry from the log ----------------------------------
open(my $fh, '<', $log) or die "Cannot open $log: $!\n";
my @lines = <$fh>;
close $fh;

my ($last_input, $last_std);
for my $i (0 .. $#lines) {
    $last_input = $i if $lines[$i] =~ /Input orientation:/;
    $last_std   = $i if $lines[$i] =~ /Standard orientation:/;
}
my $start = defined $last_input ? $last_input : $last_std;
die "No geometry block found in $log\n" unless defined $start;

my @geom;
my $i = $start + 5;    # skip the 4 header lines and the dashed line
while ($i <= $#lines && $lines[$i] !~ /^\s*-{5,}/) {
    my @f = split ' ', $lines[$i];
    die "Unexpected line in the geometry block of $log:\n$lines[$i]"
        unless @f >= 6;
    die "Atom $f[0] in $log has atomic number $f[1], which is not an element "
      . "(0 = ghost/Bq atom). Please write this input by hand.\n"
        unless $f[1] =~ /^\d+$/ && exists $sym{$f[1]};
    my $s = $sym{$f[1]};
    push @geom, sprintf("%-3s %14.8f %14.8f %14.8f", $s, $f[3], $f[4], $f[5]);
    $i++;
}
die "The last geometry block in $log is incomplete (did the job stop while "
  . "writing it?). Please check the end of the log.\n" if $i > $#lines;
die "Geometry block in $log is empty\n" unless @geom;

# ---- 2. read the template --------------------------------------------
open(my $tf, '<', $template) or die "Cannot open $template: $!\n";
my @t = <$tf>;
close $tf;
chomp @t;
s/\r$// for @t;        # tolerate Windows line endings

my @new;
if (grep { /^\s*GEOMETRY\s*$/ } @t) {
    # Placeholder mode
    @new = map { /^\s*GEOMETRY\s*$/ ? @geom : $_ } @t;
} else {
    # Structure mode: Link 0 -> route -> blank -> title -> blank ->
    #                 charge/mult -> [coordinates] -> blank -> rest
    my $k = 0;
    $k++ while $k <= $#t && $t[$k] !~ /^\s*#/;           # find route
    die "No route line (starting with #) in $template\n" if $k > $#t;
    $k++ while $k <= $#t && $t[$k] !~ /^\s*$/;           # end of route
    my $route_end = $k;                                    # blank line
    $k++;
    $k++ while $k <= $#t && $t[$k] !~ /^\s*$/;           # title section
    $k++;                                                  # blank after title
    die "No charge/multiplicity line found in $template\n"
        unless $k <= $#t && $t[$k] =~ /^\s*-?\d+(?:\s*,\s*|\s+)\d+/;
    my $cm = $k;
    my $j = $cm + 1;
    $j++ while $j <= $#t && $t[$j] !~ /^\s*$/;           # old coordinates
    my $nold = $j - $cm - 1;

    @new = (@t[0 .. $cm], @geom, @t[$j .. $#t]);
    print "Replaced $nold old coordinate lines\n" if $nold;

    # Remove geom=check (with or without options) from the route lines
    my $removed = 0;
    for my $r (0 .. $route_end - 1) {
        $removed++ if $new[$r] =~
            s/\bgeom(?:etry)?\s*=\s*(?:\(\s*check\s*(?:,\s*newredundant\s*)?\)|check)\s*//i;
        $new[$r] =~ s/\s+$//;
        if ($new[$r] =~ /\bgeom(?:etry)?\s*=\s*\S*(allcheck|check)/i) {
            warn "WARNING: route still contains a geom=...check option; please edit it by hand\n";
        }
    }
    print "Removed geom=check from the route\n" if $removed;
}

# Friendly reminder about the checkpoint file
for my $line (@new) {
    if ($line =~ /^\s*%chk\s*=\s*(\S+)/i) {
        print "Note: $out uses %chk=$1 (same as the template). Change it if you "
            . "want to keep the old checkpoint file unchanged.\n";
        last;
    }
}

# ---- 3. write the new input -------------------------------------------
my $text = join("\n", @new);
$text .= "\n" unless $text =~ /\n\z/;
$text .= "\n";          # Gaussian wants a blank line at the very end

open(my $of, '>', $out) or die "Cannot write $out: $!\n";
print $of $text;
close $of;

printf "Wrote %s with %d atoms from the last geometry in %s\n",
       $out, scalar(@geom), $log;
