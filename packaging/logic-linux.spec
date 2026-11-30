%global __os_install_post %{nil}
%global _binary_payload w9.gzdio
%global _source_payload w9.gzdio

Name:           logic-linux
Version:        1.0.1
Release:        1.mos12
Summary:        Educational logic circuit trainer
Summary(ru):    Тренажёр логических схем «Логика»
License:        MIT AND LicenseRef-Polyakov-Examples
Group:          Education
URL:            https://kpolyakov.spb.ru/prog/logic.htm
Source0:        %{name}-%{version}.tar.gz
BuildArch:      noarch
BuildRequires:  python3 >= 3.8
Requires:       python3 >= 3.8
Requires:       tkinter3
AutoReqProv:    no

%description
Independent desktop logic circuit trainer inspired by K. Polyakov's Logic.
Includes ten levels, a circuit editor, legacy .ls import and truth tables.
The original third-party example circuits retain their original rights.
This is not an official port of the original program.

%description -l ru
Независимый тренажёр по мотивам «Логики» К. Ю. Полякова: десять уровней,
конструктор схем, импорт .ls и таблицы истинности. Неофициальная реализация.
Права на исходные примеры схем сохранены за их правообладателями.

%prep
%setup -q

%build
# Pure Python, no compiled or architecture-dependent files.

%install
install -d %{buildroot}%{_bindir}
install -m 0755 packaging/logic-linux %{buildroot}%{_bindir}/logic-linux
install -d %{buildroot}%{_datadir}/logic-linux/logic_linux
install -m 0644 logic_linux/*.py %{buildroot}%{_datadir}/logic-linux/logic_linux/
install -m 0644 logic_linux/icon.png %{buildroot}%{_datadir}/logic-linux/logic_linux/
install -d %{buildroot}%{_datadir}/logic-linux/examples
install -m 0644 examples/*.ls %{buildroot}%{_datadir}/logic-linux/examples/
install -d %{buildroot}%{_datadir}/applications
install -m 0644 packaging/logic-linux.desktop %{buildroot}%{_datadir}/applications/
install -d %{buildroot}%{_datadir}/icons/hicolor/128x128/apps
install -m 0644 logic_linux/icon.png %{buildroot}%{_datadir}/icons/hicolor/128x128/apps/logic-linux.png
install -d %{buildroot}%{_datadir}/icons/hicolor/scalable/apps
install -m 0644 packaging/logic-linux.svg %{buildroot}%{_datadir}/icons/hicolor/scalable/apps/
install -d %{buildroot}%{_datadir}/doc/%{name}
install -m 0644 README.md NOTICE.md LICENSE %{buildroot}%{_datadir}/doc/%{name}/

%check
python3 -m unittest discover -s tests -p test_core.py -v

%files
%{_bindir}/logic-linux
%{_datadir}/logic-linux/
%{_datadir}/applications/logic-linux.desktop
%{_datadir}/icons/hicolor/scalable/apps/logic-linux.svg
%{_datadir}/icons/hicolor/128x128/apps/logic-linux.png
%doc %{_datadir}/doc/%{name}/

%changelog
* Wed Nov 11 2026 Logic Linux contributors <noreply@localhost> - 1.0.0-1.mos12
- Initial noarch package for MOS 12 / ROSA 2021.1, Python 3.8 and tkinter3.
