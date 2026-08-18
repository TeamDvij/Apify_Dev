from bs4 import BeautifulSoup


with open("experience_form.html", "r", encoding="utf-8") as f:
    html = f.read()

soup = BeautifulSoup(html, "html.parser")

print("\n========== SELECT VALUES ==========\n")

for select in soup.find_all("select"):
    label = None

    select_id = select.get("id")

    if select_id:
        label_tag = soup.find("label", attrs={"for": select_id})
        if label_tag:
            label = label_tag.get_text(" ", strip=True)

    selected = select.find("option", selected=True)

    print("LABEL:", label)
    print("ID:", select_id)

    if selected:
        print("SELECTED VALUE:", selected.get("value"))
        print("SELECTED TEXT:", selected.get_text(" ", strip=True))
    else:
        print("SELECTED: None")

    print("---------------------------------")


print("\n========== CHECKBOXES ==========\n")

for checkbox in soup.find_all("input", type="checkbox"):
    print(
        "ID:", checkbox.get("id"),
        "| CHECKED:", checkbox.has_attr("checked")
    )

print("\n=================================\n")