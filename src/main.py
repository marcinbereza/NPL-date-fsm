from tokenizer import Tokenizer
from pathlib import Path
import csv

def load_data(filename:str = "dates_to_transform.csv"):
	data_path = Path.cwd().resolve()/filename

	with open(data_path, 'r', encoding='utf-8') as f:
		dataset = [row.replace('\n', '') for row in f]
	return dataset[1:-2]


def save_data(origin_date:list[str], final_dates:list[int,int], filename:str = "sort_dates.csv"):
	save_path = Path.cwd().resolve()/filename
	result_dates = []

	for origin_date, data_range in zip(origin_date, final_dates):
		result_dates.append([origin_date, *data_range])

	with open(save_path, "w", encoding="utf-8", newline="") as f:
		writer = csv.writer(f)
		writer.writerow(["datowanie_okres", "rok_od", "rok_do"])
		writer.writerows(result_dates)


def get_data_range(dates):
	final_dates = []
	for date in dates:
		tokenizer = Tokenizer()
		tokenizer.setFormula(date)
		tokenizer.getSingleTokens()
		tokenizer.getMultiTokens()
		
		tokenizer.getReduce()
		tokenizer.wiek()
		tokenizer.groupDate()
		tokenizer.połowa_ćwiartka()
		
		tokenizer.roman()
		tokenizer.remZero()
		tokenizer.ok()
		tokenizer.years()
		tokenizer.remSeq()
		tokenizer.minMax()
		final_dates.append(tokenizer.Tokens)

	return final_dates


if __name__=="__main__":
	dates = load_data()
	final_dates = get_data_range(dates)

	# for date, date_range in zip(dates, final_dates):
	# 	print(f'{f'{date:<40}'}{date_range}')
	save_data(dates, final_dates)
	print("Dates have been converted to ranges.")